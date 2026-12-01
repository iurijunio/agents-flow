+++
name = "secrets"
paths = [
  "**/.env", "**/.env.*", "**/*.env", "**/secrets/**", "**/*.pem", "**/*.key", "**/*.p12",
  "**/credentials*.json", "**/id_rsa*", "**/.aws/**",
]
+++

# Secrets
- A secret is a decision for the user (decision gate). Do not create, rotate or replace one without
  approval in the work file.
- Never write a real value in a tracked file. Put it in `.env`, and keep the key in `.env.example`
  with an empty or fake value.
- Never print a secret in a log, a command output, a test fixture or an error message. Read it from
  the environment and show only its name.
- Do not commit `.env`, a key file or a credentials file. Check that `.gitignore` covers it before
  you write one.
- Do not read a secret file to inspect the project. Ask the user for the behavior you need.
- When a secret leaked into a commit, tell the user at once: the value must be rotated, not only
  removed from the file.
