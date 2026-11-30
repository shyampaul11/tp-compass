"""Account-local assessment persistence, optimistic writes and owned-data deletion."""
from __future__ import annotations

from contextlib import contextmanager
import builtins
import ctypes
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
from uuid import uuid4

from .policy import extract_policy


class Conflict(RuntimeError):
    """A concurrent update changed the assessment; reload before writing."""


class StorageError(RuntimeError):
    """The private storage location or its permissions cannot be verified."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _final_path(path: Path) -> Path:
    """Resolve the path opened by this process, including Windows Store redirection."""
    if os.name != "nt":
        return path.resolve()
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                  ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD,
                                  wintypes.HANDLE]
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.GetFinalPathNameByHandleW.argtypes = [wintypes.HANDLE, wintypes.LPWSTR,
                                               wintypes.DWORD, wintypes.DWORD]
    kernel.GetFinalPathNameByHandleW.restype = wintypes.DWORD
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.CreateFileW(str(path), 0, 7, None, 3, 0x02000000, None)
    if handle == ctypes.c_void_p(-1).value:
        raise StorageError("Cannot open private storage for actual-path verification.")
    try:
        buffer = ctypes.create_unicode_buffer(32768)
        length = kernel.GetFinalPathNameByHandleW(handle, buffer, len(buffer), 0)
        if not length or length >= len(buffer):
            raise StorageError("Cannot resolve the actual private storage path.")
        result = buffer.value
        if result.startswith("\\\\?\\UNC\\"):
            raise StorageError("Network paths are not permitted for private storage.")
        return Path(result.removeprefix("\\\\?\\"))
    finally:
        kernel.CloseHandle(handle)


def _check_location(path: Path) -> None:
    workspace = Path(__file__).resolve().parent.parent
    resolved = path.resolve()
    if resolved in (Path(resolved.anchor), Path.home().resolve()):
        raise StorageError("Private storage requires a dedicated application directory.")
    if resolved == workspace or workspace in resolved.parents:
        raise StorageError("Private storage must stay outside the project workspace.")
    sync_names = ("onedrive", "dropbox", "google drive", "googledrive", "icloud")
    if any(part.lower().startswith(sync_names) for part in resolved.parts):
        raise StorageError("Private storage must stay outside synchronized folders.")
    for name in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        value = os.environ.get(name)
        if value:
            sync = Path(value).resolve()
            if resolved == sync or sync in resolved.parents:
                raise StorageError("Private storage cannot be inside OneDrive.")
    if str(resolved).startswith("\\\\"):
        raise StorageError("Private storage must be a local directory.")


def _secure_windows(path: Path) -> dict:
    if os.name != "nt":
        raise StorageError("Account ACL verification requires Windows.")
    # DACL-only Win32 calls avoid PowerShell Set-Acl requesting SeSecurityPrivilege
    # for unrelated audit/SACL information on an existing AppData directory.
    from ctypes import wintypes as w
    adv = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    pointer = ctypes.c_void_p
    kernel.GetCurrentProcess.restype = w.HANDLE
    kernel.CloseHandle.argtypes = [w.HANDLE]
    kernel.LocalFree.argtypes = [pointer]
    adv.OpenProcessToken.argtypes = [w.HANDLE, w.DWORD, ctypes.POINTER(w.HANDLE)]
    adv.GetTokenInformation.argtypes = [w.HANDLE, ctypes.c_int, pointer, w.DWORD,
                                        ctypes.POINTER(w.DWORD)]
    adv.ConvertSidToStringSidW.argtypes = [pointer, ctypes.POINTER(w.LPWSTR)]
    adv.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [
        w.LPCWSTR, w.DWORD, ctypes.POINTER(pointer), ctypes.POINTER(w.DWORD)]
    adv.GetSecurityDescriptorDacl.argtypes = [pointer, ctypes.POINTER(w.BOOL),
                                             ctypes.POINTER(pointer), ctypes.POINTER(w.BOOL)]
    adv.SetNamedSecurityInfoW.argtypes = [w.LPWSTR, ctypes.c_int, w.DWORD, pointer, pointer,
                                        pointer, pointer]
    adv.SetNamedSecurityInfoW.restype = w.DWORD
    adv.GetNamedSecurityInfoW.argtypes = [w.LPWSTR, ctypes.c_int, w.DWORD,
                                        ctypes.POINTER(pointer), ctypes.POINTER(pointer),
                                        ctypes.POINTER(pointer), ctypes.POINTER(pointer),
                                        ctypes.POINTER(pointer)]
    adv.GetNamedSecurityInfoW.restype = w.DWORD
    adv.GetSecurityDescriptorControl.argtypes = [pointer, ctypes.POINTER(w.WORD),
                                                ctypes.POINTER(w.DWORD)]
    adv.GetAclInformation.argtypes = [pointer, pointer, w.DWORD, ctypes.c_int]
    adv.GetAce.argtypes = [pointer, w.DWORD, ctypes.POINTER(pointer)]

    def sid_string(sid):
        value = w.LPWSTR()
        if not adv.ConvertSidToStringSidW(sid, ctypes.byref(value)):
            raise StorageError("Cannot verify account SID.")
        try:
            return value.value
        finally:
            kernel.LocalFree(ctypes.cast(value, pointer))

    token = w.HANDLE()
    descriptor = pointer()
    actual_descriptor = pointer()
    try:
        if not adv.OpenProcessToken(kernel.GetCurrentProcess(), 8, ctypes.byref(token)):
            raise StorageError("Cannot inspect current account token.")
        length = w.DWORD()
        adv.GetTokenInformation(token, 1, None, 0, ctypes.byref(length))
        buffer = ctypes.create_string_buffer(length.value)
        if not adv.GetTokenInformation(token, 1, buffer, len(buffer), ctypes.byref(length)):
            raise StorageError("Cannot inspect current account SID.")
        account_sid = sid_string(pointer.from_buffer(buffer))
        inheritance = "OICI" if path.is_dir() else ""
        sddl = f"D:P(A;{inheritance};FA;;;{account_sid})(A;{inheritance};FA;;;SY)"
        if not adv.ConvertStringSecurityDescriptorToSecurityDescriptorW(
                sddl, 1, ctypes.byref(descriptor), None):
            raise StorageError("Cannot create private account ACL.")
        present, defaulted, dacl = w.BOOL(), w.BOOL(), pointer()
        if not adv.GetSecurityDescriptorDacl(descriptor, ctypes.byref(present),
                                              ctypes.byref(dacl), ctypes.byref(defaulted)):
            raise StorageError("Cannot create private account DACL.")
        result = adv.SetNamedSecurityInfoW(str(path), 1, 0x80000004, None, None, dacl, None)
        if result:
            raise StorageError(f"Private account DACL update failed (Windows error {result}).")
        actual_dacl = pointer()
        result = adv.GetNamedSecurityInfoW(str(path), 1, 4, None, None,
                                           ctypes.byref(actual_dacl), None,
                                           ctypes.byref(actual_descriptor))
        if result or not actual_dacl:
            raise StorageError("Cannot read back private account DACL.")
        control, revision = w.WORD(), w.DWORD()
        if (not adv.GetSecurityDescriptorControl(actual_descriptor, ctypes.byref(control),
                                                  ctypes.byref(revision))
                or not control.value & 0x1000):
            raise StorageError("Private account ACL inheritance is not protected.")
        info = (w.DWORD * 3)()
        if not adv.GetAclInformation(actual_dacl, info, ctypes.sizeof(info), 2) or info[0] != 2:
            raise StorageError("Private account ACL has unexpected entries.")
        principals = []
        for index in range(info[0]):
            ace = pointer()
            if not adv.GetAce(actual_dacl, index, ctypes.byref(ace)) or ace.value is None:
                raise StorageError("Cannot verify private ACL entries.")
            ace_type = ctypes.c_ubyte.from_address(ace.value).value
            flags = ctypes.c_ubyte.from_address(ace.value + 1).value
            mask = w.DWORD.from_address(ace.value + 4).value
            principal = sid_string(pointer(ace.value + 8))
            if (ace_type != 0 or flags != (3 if path.is_dir() else 0) or mask != 0x1F01FF
                    or principal not in (account_sid, "S-1-5-18")):
                raise StorageError("Private ACL has unexpected permissions or principals.")
            principals.append(principal)
        if set(principals) != {account_sid, "S-1-5-18"}:
            raise StorageError("Private ACL does not cover both required accounts.")
        return {"verified": True, "account_sid": account_sid, "principals": principals}
    finally:
        if token:
            kernel.CloseHandle(token)
        if descriptor:
            kernel.LocalFree(descriptor)
        if actual_descriptor:
            kernel.LocalFree(actual_descriptor)


class Store:
    """SQLite JSON records; each assessment owns its copied policy and checkpoint directory."""

    def __init__(self, root: Path | None = None, verify_acl: bool = True):
        if not verify_acl and root is None:
            raise StorageError("ACL bypass requires an explicitly injected test directory.")
        if root is None:
            configured = os.environ.get("TP_COMPASS_PRIVATE_ROOT")
            local = os.environ.get("LOCALAPPDATA")
            if not configured and not local:
                raise StorageError("LOCALAPPDATA is unavailable; private storage is not configured.")
            if configured:
                root = Path(configured)
            elif local:
                root = Path(local) / "TPCompass"
            else:
                raise StorageError("LOCALAPPDATA is unavailable; private storage is not configured.")
        requested = Path(root).absolute()
        _check_location(requested)
        # Reject linked ancestors rather than silently following a junction into another location.
        for ancestor in (requested, *requested.parents):
            if ancestor.exists() and (ancestor.is_symlink() or ancestor.is_junction()):
                raise StorageError("Private storage cannot use symlink or junction ancestors.")
        requested.mkdir(parents=True, exist_ok=True)
        # An existing AppData directory may resolve to the real directory while newly
        # created children are redirected by Microsoft Store Python into LocalCache.
        # Resolve a new empty probe, then use its physical parent consistently.
        probe = requested / (".storage-probe-" + uuid4().hex)
        try:
            with probe.open("xb"):
                pass
            self.root = _final_path(probe).parent
        finally:
            probe.unlink(missing_ok=True)
        _check_location(self.root)
        self.verify_acl = verify_acl
        self.security = {"verified": False, "actual_root": str(self.root)}
        if verify_acl:
            self.security.update(_secure_windows(self.root))
        self.assessments = self.root / "assessments"
        self.assessments.mkdir(exist_ok=True)
        self._guard(self.assessments)
        if verify_acl:
            _secure_windows(self.assessments)
        self.database = self.root / "assessments.sqlite"
        if self.database.exists():
            self._guard(self.database)
            if verify_acl:
                _secure_windows(self.database)
        with self._connection() as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA secure_delete=ON")
            connection.execute("CREATE TABLE IF NOT EXISTS assessments "
                               "(id TEXT PRIMARY KEY, version INTEGER NOT NULL, record TEXT NOT NULL)")
        if verify_acl:
            _secure_windows(self.database)

    def _guard(self, path: Path, tree: bool = False) -> Path:
        resolved = path.resolve()
        if resolved != self.root and self.root not in resolved.parents:
            raise StorageError("Private path escapes the owned storage root.")
        for ancestor in (path, *path.parents):
            if ancestor == self.root:
                break
            if ancestor.exists() and (ancestor.is_symlink() or ancestor.is_junction()):
                raise StorageError("Linked private assets are not permitted.")
        if path.exists() and _final_path(path) != resolved:
            raise StorageError("Private path resolution changed unexpectedly.")
        if tree and path.exists():
            for child in path.iterdir():
                self._guard(child, tree=child.is_dir())
        return resolved

    @contextmanager
    def _connection(self):
        self._guard(self.database)
        connection = sqlite3.connect(str(self.database), timeout=15)
        try:
            connection.execute("PRAGMA busy_timeout=15000")
            connection.execute("PRAGMA secure_delete=ON")
            yield connection
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def assessment_dir(self, assessment_id: str) -> Path:
        if not isinstance(assessment_id, str) or not re.fullmatch(r"[0-9a-f]{32}", assessment_id):
            raise ValueError("Assessment ID must be a UUID hex identifier.")
        return self._guard(self.assessments / assessment_id)

    def create(self, filename: str, content: bytes) -> dict:
        policy = extract_policy(filename, content)
        assessment_id = uuid4().hex
        directory = self.assessment_dir(assessment_id)
        directory.mkdir()
        try:
            if self.verify_acl:
                _secure_windows(directory)
            asset = directory / ("policy." + policy["format"])
            asset.write_bytes(content)
            self._guard(asset)
            if self.verify_acl:
                _secure_windows(asset)
            policy["path"] = str(asset)
            timestamp = _now()
            record = {"id": assessment_id, "revision": 1, "state": "awaiting_fact_confirmation",
                      "policy": policy, "checkpoint_path": str(directory / "checkpoints.sqlite"),
                      "facts": [], "clarifications": [], "findings": [],
                      "budgets": {"searches": 0, "area_passes": {}, "operations": {}},
                      "events": [], "approval": None, "confirmed_revision": None,
                      "revision_history": [], "lock_version": 0,
                      "created_at": timestamp, "updated_at": timestamp}
            with self._connection() as connection:
                connection.execute("INSERT INTO assessments VALUES (?, ?, ?)",
                                   (assessment_id, 0, json.dumps(record, ensure_ascii=False)))
            return record
        except BaseException:
            self._guard(directory, tree=True)
            shutil.rmtree(directory)
            raise

    def get(self, assessment_id: str) -> dict:
        self.assessment_dir(assessment_id)
        with self._connection() as connection:
            row = connection.execute("SELECT record FROM assessments WHERE id=?",
                                     (assessment_id,)).fetchone()
        if row is None:
            raise KeyError(assessment_id)
        return json.loads(row[0])

    def list(self) -> builtins.list[dict]:
        with self._connection() as connection:
            rows = connection.execute("SELECT record FROM assessments ORDER BY rowid DESC").fetchall()
        return [json.loads(row[0]) for row in rows]

    def _validate(self, record: dict) -> None:
        directory = self.assessment_dir(record["id"])
        expected_asset = directory / ("policy." + record["policy"]["format"])
        if (Path(record["policy"]["path"]) != expected_asset
                or Path(record["checkpoint_path"]) != directory / "checkpoints.sqlite"):
            raise StorageError("Assessment private paths cannot be changed.")
        self._guard(expected_asset)
        self._guard(directory / "checkpoints.sqlite")
        approval = record.get("approval")
        if record.get("state") == "approved" or approval is not None:
            if (not isinstance(approval, dict) or approval.get("explicit") is not True
                    or approval.get("actor") not in ("user", "verification_simulated_user")
                    or approval.get("revision") != record["revision"]
                    or record.get("confirmed_revision") != record["revision"]):
                raise ValueError("Approval requires explicit user approval and fact confirmation "
                                 "for the current revision.")

    def _write(self, connection, record: dict, expected_version: int) -> dict:
        record = json.loads(json.dumps(record, ensure_ascii=False))
        self._validate(record)
        record["lock_version"] = expected_version + 1
        record["updated_at"] = _now()
        result = connection.execute("UPDATE assessments SET version=?, record=? "
                                    "WHERE id=? AND version=?",
                                    (record["lock_version"], json.dumps(record, ensure_ascii=False),
                                     record["id"], expected_version))
        if result.rowcount != 1:
            raise Conflict("Assessment changed or was deleted; reload the latest version.")
        return record

    def save(self, record: dict, expected_version: int | None = None) -> dict:
        expected = record["lock_version"] if expected_version is None else expected_version
        with self._connection() as connection:
            return self._write(connection, record, expected)

    def mutate(self, assessment_id: str, fn) -> dict:
        """Run a short synchronous record mutation atomically; never perform model work here."""
        self.assessment_dir(assessment_id)
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute("SELECT record FROM assessments WHERE id=?",
                                     (assessment_id,)).fetchone()
            if row is None:
                raise KeyError(assessment_id)
            record = json.loads(row[0])
            version = record["lock_version"]
            result = fn(record)
            if isinstance(result, dict):
                record = result
            if record.get("id") != assessment_id:
                raise ValueError("Mutation cannot change assessment identity.")
            return self._write(connection, record, version)

    def delete(self, assessment_id: str, confirmed: bool = False) -> None:
        if confirmed is not True:
            raise ValueError("Explicit deletion confirmation is required.")
        directory = self.assessment_dir(assessment_id)
        self._guard(directory, tree=True)
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            exists = connection.execute("SELECT 1 FROM assessments WHERE id=?",
                                        (assessment_id,)).fetchone()
            if exists is None:
                raise KeyError(assessment_id)
            if directory.exists():
                shutil.rmtree(directory)
            connection.execute("DELETE FROM assessments WHERE id=?", (assessment_id,))
        # Truncate app-managed WAL remnants after scoped logical deletion. Not secure erasure.
        with self._connection() as connection:
            connection.execute("PRAGMA wal_checkpoint(TRUNCATE)")
