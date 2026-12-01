+++
name = "dependencies"
paths = [
  "**/package.json", "**/pyproject.toml", "**/requirements*.txt", "**/Pipfile", "**/poetry.lock",
  "**/Cargo.toml", "**/go.mod", "**/pom.xml", "**/build.gradle", "**/build.gradle.kts",
  "**/Gemfile", "**/composer.json", "**/*.csproj", "**/pubspec.yaml",
]
+++

# Dependencies
- A new dependency is a decision for the user (decision gate). Get the approval in the work file
  before you add it.
- Pin an exact version. Do not use a range, a floating tag or `latest`.
- Prefer the standard library and an existing dependency over a new one. Say why the new dependency
  is needed.
- Do not leave a dependency commented out in the manifest. Remove it or keep it.
- Change one dependency per task. Do not mix an upgrade with a feature change.
- Run the project's install command after the change and report its result.
- Do not add a dependency that needs a native build step without telling the user.
