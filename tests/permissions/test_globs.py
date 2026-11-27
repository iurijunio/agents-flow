from agents_flow.permissions.globs import expand_braces, opencode_globs


def test_braces_expand_in_order():
    assert expand_braces("keys/{a,b}.{pem,key}") == ("keys/a.pem", "keys/a.key", "keys/b.pem", "keys/b.key")
    assert expand_braces(".env") == (".env",)


def test_opencode_globs_flatten_double_stars_and_add_a_nested_form():
    assert opencode_globs("**/*.pem") == ("*.pem",)
    assert opencode_globs("**/id_rsa*") == ("*id_rsa*",)
    assert opencode_globs(".env") == (".env", "*/.env")
    assert opencode_globs("secrets/**") == ("secrets/*", "*/secrets/*")
    assert opencode_globs("{a,b}.key") == ("a.key", "*/a.key", "b.key", "*/b.key")
