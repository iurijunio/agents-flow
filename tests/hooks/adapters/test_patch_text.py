from agents_flow.hooks.adapters.patch_text import is_patch_command, patch_deletes, patch_paths

PATCH = "*** Begin Patch\n*** Add File: a.md\n+x\n*** Delete File: b.py \n*** End Patch\n"


def test_patch_paths_and_deletes():
    assert patch_paths(PATCH) == ("a.md", "b.py")
    assert patch_deletes(PATCH) == ("b.py",)


def test_patch_command_needs_the_tool_and_a_patch():
    assert is_patch_command("apply_patch <<EOF\n" + PATCH)
    assert not is_patch_command(PATCH)
    assert not is_patch_command("apply_patch --help")


def test_text_without_headers_names_no_files():
    assert (patch_paths("plain"), patch_deletes("")) == ((), ())
