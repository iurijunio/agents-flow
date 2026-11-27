from pathlib import Path

from agents_flow.skill_scripts.repo.facts import Fact
from agents_flow.skill_scripts.repo.manifests import stack_facts
from tests.skill_scripts.repo.sample_repo import PACKAGE, write_sample_repo
from tests.skill_scripts.sample_docs import write_doc


def test_python_stack(tmp_path: Path) -> None:
    facts = stack_facts(write_sample_repo(tmp_path))
    assert facts == [Fact("pyproject.toml", 3, "python >=3.13"), Fact("pyproject.toml", 5, "httpx==0.28.1")]


def test_node_stack_skips_own_version(tmp_path: Path) -> None:
    write_doc(tmp_path, "package.json", PACKAGE)
    texts = [fact.text for fact in stack_facts(tmp_path)]
    assert texts == ["node >=20", "react ^18.3.1"]


def test_go_and_rust_stack(tmp_path: Path) -> None:
    write_doc(tmp_path, "go.mod", "module x\n\ngo 1.23\n\nrequire (\n\tgithub.com/a/b v1.2.0\n)\n")
    write_doc(
        tmp_path, "Cargo.toml", '[package]\nedition = "2021"\n\n[dependencies]\nserde = { version = "1" }\n'
    )
    texts = [fact.text for fact in stack_facts(tmp_path)]
    assert texts == ["rust edition 2021", "serde 1", "go 1.23", "github.com/a/b v1.2.0"]


def test_requirements_file(tmp_path: Path) -> None:
    write_doc(tmp_path, "requirements-dev.txt", "# tools\npytest==8.4.2\nrequests\n")
    assert stack_facts(tmp_path) == [Fact("requirements-dev.txt", 2, "pytest==8.4.2")]
