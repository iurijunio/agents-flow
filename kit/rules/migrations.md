+++
name = "migrations"
paths = [
  "**/migrations/**", "**/migration/**", "**/migrate/**", "**/schema.prisma", "**/db/schema.rb",
]
+++

# Migrations
- A migration or a schema change is a decision for the user (decision gate). Get the approval in
  the work file before you write it.
- Each schema change is one new migration file with the next number. One change, one migration.
- Do not edit a migration that was applied or released. Write a new migration that changes it.
- Each migration can run on a database at the previous version. Record the schema version in the
  database if the project's tool does it.
- Write the down step if the project's tool supports it.
- Do not mix a schema change and a data change in one migration.
- Run migrations only through the project's command. Do not change the database by hand.
- Change the code that reads the schema in the same task as the migration.
