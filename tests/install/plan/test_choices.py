from pathlib import Path

from agents_flow.install.manifest import Install, KitVersion, Manifest, SharedFile, write_pending
from agents_flow.install.merge.result import OwnedEntry
from agents_flow.install.plan.choices import Choices, Previous, merge_prior, read_previous

PATH = ".claude/settings.json"
ENTRY = OwnedEntry("/hooks/Stop", {"command": "x"}, True)


def previous_with(choices: dict, created: bool = False) -> Previous:
    install = Install(KitVersion("0.1.0", "abc"), ("claude",), "python3")
    return Previous(Manifest(install, {}, {PATH: SharedFile("json", created, (ENTRY,), choices)}))


def test_merge_prior_joins_earlier_choices_and_new_answers():
    previous = previous_with({"/a": "kit", "/b": "kit"}, created=True)
    prior = merge_prior(previous, PATH, Choices(shared={PATH: {"/b": "user"}}))
    assert (prior.choice("/a"), prior.choice("/b"), prior.choice("/c")) == ("kit", "user", "user")
    assert prior.entries == (ENTRY,)
    assert prior.created


def test_merge_prior_of_a_first_install_owns_nothing():
    prior = merge_prior(Previous(), PATH, Choices())
    assert (prior.entries, prior.created) == ((), False)


def test_pending_marks_a_file_as_created(tmp_path: Path):
    write_pending(tmp_path, frozenset({PATH}))
    previous = read_previous(tmp_path)
    assert previous.manifest is None
    assert merge_prior(previous, PATH, Choices()).created
