"""Private document and persistence boundaries; all policies are generated in memory."""
import hashlib
import io
import json
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pymupdf
import pytest


def api():
    try:
        from tp_compass import policy, private_store
    except ImportError:
        pytest.fail("Local policy extraction and private persistence are missing")
    return policy, private_store


def docx(*paragraphs, xml=None):
    stream = io.BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", xml or (
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:body>' + ''.join(f'<w:p><w:r><w:t>{p}</w:t></w:r></w:p>'
                                for p in paragraphs) + '</w:body></w:document>'))
    return stream.getvalue()


def pdf(pages):
    with pymupdf.open() as document:
        for text in pages:
            page = document.new_page()
            if text:
                page.insert_text((72, 72), text)
        return document.tobytes()


@pytest.fixture
def private_root():
    # TemporaryDirectory stays outside the synchronized project, including on Windows.
    with tempfile.TemporaryDirectory(prefix="tpcompass-test-") as directory:
        yield Path(directory) / "private"


def test_docx_passages_are_exact_and_do_not_invent_physical_pages():
    policy, _ = api()
    content = docx("The provider charges actual costs.", "Recipients review allocation keys.")
    result = policy.extract_policy("policy.docx", content)
    assert result["page_count"] is None
    assert result["sha256"] == hashlib.sha256(content).hexdigest()
    assert result["passages"] == [
        {"id": "P1", "text": "The provider charges actual costs.", "locator": "Paragraph 1",
         "page": None, "paragraph": 1},
        {"id": "P2", "text": "Recipients review allocation keys.", "locator": "Paragraph 2",
         "page": None, "paragraph": 2},
    ]


def test_pdf_passages_link_to_physical_pages_and_reject_scans():
    policy, _ = api()
    result = policy.extract_policy("policy.pdf", pdf(["First policy passage.", "Second passage."]))
    assert result["page_count"] == 2
    assert [(p["page"], p["text"].strip()) for p in result["passages"]] == [
        (1, "First policy passage."), (2, "Second passage.")]
    assert "page 2" in result["passages"][1]["locator"].lower()
    with pytest.raises(policy.PolicyError, match="scann|text"):
        policy.extract_policy("scan.pdf", pdf([""]))


@pytest.mark.parametrize("name,content", [
    ("x.txt", b"not a supported document"), ("x.pdf", b"invalid"),
    ("x.docx", b"invalid"), ("x.pdf", b"x" * (10 * 1024 * 1024 + 1)),
])
def test_invalid_unsupported_and_oversized_uploads_are_rejected(name, content):
    policy, _ = api()
    with pytest.raises(policy.PolicyError):
        policy.extract_policy(name, content)


def test_document_limits_encryption_and_xml_entities_are_rejected():
    policy, _ = api()
    with pytest.raises(policy.PolicyError, match="10"):
        policy.extract_policy("long.pdf", pdf(["Policy."] * 11))
    with pymupdf.open(stream=pdf(["Private policy."]), filetype="pdf") as document:
        encrypted = document.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256,
                                     owner_pw="owner", user_pw="secret")
    with pytest.raises(policy.PolicyError, match="(?i)encrypt"):
        policy.extract_policy("encrypted.pdf", encrypted)
    with pytest.raises(policy.PolicyError, match="word"):
        policy.extract_policy("long.docx", docx("word " * 12001))
    with pytest.raises(policy.PolicyError, match="entit|DTD"):
        policy.extract_policy("entity.docx", docx(xml='''<!DOCTYPE x [<!ENTITY s SYSTEM
            "file:///C:/secret">]><x>&s;</x>'''))
    with pytest.raises(policy.PolicyError, match="compress|size|large"):
        policy.extract_policy("bomb.docx", docx("x" * 2_000_000))


def test_create_persists_assets_checkpoint_and_resume_fields(private_root):
    _, storage = api()
    store = storage.Store(private_root, verify_acl=False)
    content = docx("A fictional service policy.")
    record = store.create("../../policy.docx", content)
    assert record["state"] == "awaiting_fact_confirmation"
    assert record["confirmed_revision"] is None and record["approval"] is None
    assert record["facts"] == [] and record["lock_version"] == 0
    assert Path(record["policy"]["path"]).read_bytes() == content
    assert Path(record["checkpoint_path"]).parent == store.assessment_dir(record["id"])
    record["budgets"]["searches"] = 9
    record["budgets"]["operations"]["area1"] = {"attempts": 2, "repaired": True}
    record["events"].append({"event": "paused"})
    record["revision_history"].append({"revision": 1, "findings": []})
    saved = store.save(record)
    assert saved["lock_version"] == 1
    resumed = storage.Store(private_root, verify_acl=False).get(record["id"])
    assert resumed == saved
    assert store.list()[0]["id"] == record["id"]


def test_stale_writes_fail_and_mutation_is_atomic(private_root):
    _, storage = api()
    store = storage.Store(private_root, verify_acl=False)
    original = store.create("policy.docx", docx("Policy wording."))
    current = store.get(original["id"])
    current["state"] = "paused"
    store.save(current)
    original["state"] = "running"
    with pytest.raises(storage.Conflict):
        store.save(original)
    def increment(_):
        return store.mutate(original["id"], lambda r: r["budgets"].update(
            searches=r["budgets"]["searches"] + 1))
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(increment, range(12)))
    assert store.get(original["id"])["budgets"]["searches"] == 12


def test_approval_requires_explicit_current_revision_and_fact_confirmation(private_root):
    _, storage = api()
    store = storage.Store(private_root, verify_acl=False)
    record = store.create("policy.docx", docx("Policy wording."))
    record["state"] = "approved"
    for approval, confirmed in [(None, None), ({"revision": 1, "explicit": True,
        "actor": "user"}, None), ({"revision": 0, "explicit": True, "actor": "user"}, 1),
        ({"revision": 1, "explicit": True, "actor": "model"}, 1)]:
        record["approval"], record["confirmed_revision"] = approval, confirmed
        with pytest.raises(ValueError, match="approv|confirm|revision"):
            store.save(record)
    record["approval"] = {"revision": 1, "explicit": True, "actor": "user"}
    record["confirmed_revision"] = 1
    assert store.save(record)["state"] == "approved"


def test_scoped_deletion_requires_confirmation_and_preserves_unowned_files(private_root):
    _, storage = api()
    store = storage.Store(private_root, verify_acl=False)
    untouched = private_root / "fixtures" / "original.docx"
    untouched.parent.mkdir()
    untouched.write_bytes(docx("Original fictional document."))
    record = store.create("policy.docx", untouched.read_bytes())
    other = store.create("other.docx", docx("Other document."))
    owned = store.assessment_dir(record["id"])
    (owned / "checkpoints.sqlite").write_bytes(b"private checkpoint")
    (owned / "cache.json").write_text(json.dumps({"fictional": "private"}))
    with pytest.raises(ValueError, match="confirm"):
        store.delete(record["id"])
    store.delete(record["id"], confirmed=True)
    assert not owned.exists() and untouched.exists()
    assert store.get(other["id"])["id"] == other["id"]
    with pytest.raises(KeyError):
        store.get(record["id"])
    with pytest.raises(ValueError):
        store.delete("../../fixtures", confirmed=True)


def test_private_root_rejects_workspace_sync_and_symlink_escape(private_root):
    _, storage = api()
    with pytest.raises(storage.StorageError):
        storage.Store(Path.cwd() / "private", verify_acl=False)
    with pytest.raises(storage.StorageError):
        storage.Store(private_root / "OneDrive" / "private", verify_acl=False)
    store = storage.Store(private_root, verify_acl=False)
    record = store.create("policy.docx", docx("Policy."))
    with pytest.raises(ValueError):
        store.assessment_dir("../outside")
    # Directory symlinks require administrator/developer mode on Windows.
    owned = store.assessment_dir(record["id"])
    outside = private_root.parent / "outside"
    outside.mkdir()
    asset = outside / "keep.txt"
    asset.write_text("keep")
    try:
        (owned / "escape").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlink creation is unavailable for this Windows account")
    with pytest.raises(storage.StorageError):
        store.delete(record["id"], confirmed=True)
    assert asset.read_text() == "keep"


def test_checkpoint_symlink_cannot_escape_private_assessment(private_root):
    _, storage = api()
    store = storage.Store(private_root, verify_acl=False)
    record = store.create("policy.docx", docx("Policy wording."))
    outside = private_root.parent / "external.sqlite"
    outside.write_bytes(b"untouched")
    try:
        Path(record["checkpoint_path"]).symlink_to(outside)
    except OSError:
        pytest.skip("File symlink creation is unavailable for this Windows account")
    record["state"] = "paused"
    with pytest.raises(storage.StorageError):
        store.save(record)
    assert outside.read_bytes() == b"untouched"


def test_private_root_cannot_be_filesystem_or_profile_root(private_root):
    _, storage = api()
    for root in (Path.home(), Path(private_root.anchor)):
        with pytest.raises(storage.StorageError):
            storage.Store(root, verify_acl=False)


def test_security_bypass_is_not_available_for_default_application_storage():
    _, storage = api()
    with pytest.raises(storage.StorageError):
        storage.Store(verify_acl=False)


@pytest.mark.skipif(os.name != "nt", reason="Windows account ACL boundary")
def test_real_windows_acl_is_account_and_system_only(private_root):
    _, storage = api()
    store = storage.Store(private_root)
    assert store.security["verified"] is True
    assert store.security["principals"] == [store.security["account_sid"], "S-1-5-18"]
    record = store.create("policy.docx", docx("Fictional policy only."))
    assert store.get(record["id"])["policy"]["passages"][0]["text"] == "Fictional policy only."
    store.delete(record["id"], confirmed=True)


def test_utf16_xml_dtd_is_rejected_before_parsing():
    policy, _ = api()
    body = ('<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE w:document ['
            '<!ENTITY x "untrusted">]><w:document '
            'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:body><w:p><w:r><w:t>&x;</w:t></w:r></w:p></w:body></w:document>')
    stream = io.BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", body.encode("utf-16"))
    with pytest.raises(policy.PolicyError, match="entit|DTD"):
        policy.extract_policy("entity.docx", stream.getvalue())
