# Generating README from MLH & GitHub

This project includes a template and a small script to populate a README using public data from MLH and GitHub.

Quick start (PowerShell):

```powershell
# from repo root
python .\scripts\populate_readme.py --mlh your-mlh-username --github your-github-username --output README.md
```

Notes:
- The script uses only the Python standard library and will create `README.md` from `README_template.md`.
- For best results provide your GitHub username and your MLH username. The script tries to extract the name, bio, top repos, and languages.
- If you want to tweak the template, edit `README_template.md` and re-run the script.

If you'd like, I can run the script here (if you provide your MLH and GitHub usernames) and commit the generated `README.md` to the repo.
