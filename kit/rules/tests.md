+++
name = "tests"
paths = [
  "tests/**", "test/**", "**/__tests__/**", "**/test_*.py", "**/*_test.py", "**/*_test.go",
  "**/*.{test,spec}.{js,jsx,ts,tsx,mjs,cjs}", "spec/**",
]
+++

# Tests
- Tests mirror the source folders: one test file for each source file, in the same subfolder.
- Each test checks one behavior. The name says the behavior, not the function.
- Each Gherkin scenario of the work file has at least one test.
- Tests do not depend on order, the clock, the network or files outside a temporary folder.
- Use the project's fixtures folder for sample data. Do not read real user data or secrets.
- Do not weaken, skip or delete a failing test to make a check pass. Weak forms: a removed test,
  `.skip` or `xit`, an assertion that always passes (`toBeDefined()`, `toBeTruthy()`,
  `assert True`), `getAll...[0]` where one item is expected. A test that is wrong is a finding for
  the user.
- Do not run the test suite yourself. `verifier` runs it when a task is built.
