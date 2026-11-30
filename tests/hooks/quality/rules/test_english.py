from agents_flow.hooks.quality.rules.english import check
from tests.hooks.quality.rules.rule_input import rule_input


def test_non_ascii_names_comments_and_docstrings_are_reported_once_per_line():
    text = '"""Módulo."""\n\n# preço\npreço = 1  # é\nok = "texto com ç"\n'
    assert [item.line for item in check(rule_input(text))] == [1, 3, 4]


def test_ascii_code_passes():
    assert check(rule_input('"""Module."""\nprice = 1  # cost\n')) == []


def test_attributes_aliases_and_keywords_are_reported():
    text = "import os as só\nself.nome_é = 1\nrun(número=2)\n"
    assert [item.line for item in check(rule_input(text))] == [1, 2, 3]
