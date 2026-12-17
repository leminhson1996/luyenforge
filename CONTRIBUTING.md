# Contributing

Bug reports, fixes and new lessons are welcome. For anything large, open an issue first.

## Lessons

Lessons are plain files in `curriculum/`, so you can add one without touching the app. See "Adding content"
in the [README](README.md#adding-content). Skills shown as "coming soon" are the ones that still need a lesson.

- Write your own text and examples. Don't copy from books, courses or other sites.
- Start from a small, concrete example, and define each term the first time you use it.
- Check that the starter code fails the tests and that your reference solution passes them. Don't commit
  the solution.
- Security labs must stay on internal-only networks and attack only their own containers.

## Code

Run these before opening a pull request:

```bash
cd backend && uv run pytest
cd frontend && npx tsc --noEmit && npx eslint app components lib
```

By contributing, you agree that your work is released under the [MIT License](LICENSE).
