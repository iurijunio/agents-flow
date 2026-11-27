from agents_flow.skill_scripts.repo import facts


def test_labels_carry_file_line() -> None:
    assert facts.Fact("a.toml", 3, "python 3").label() == "python 3 — a.toml:3"
    assert facts.Command("test", "pytest", "Makefile", 2).label() == "test: pytest — Makefile:2"
