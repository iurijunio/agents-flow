"""Skill scripts: deterministic doc work that skills run instead of the model.

Each entry module (`work`, `product`, `repo_map`, `constitution`) exports
`main(argv: list[str], root: Path) -> int`. Standard library only; the package is vendored into
`.agents-flow/runtime/` and called by a launcher in the skill's `scripts/` folder.
"""
