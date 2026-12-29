# PyPI einrichten (einmalig)

Damit GitHub TokenMultiMeter automatisch auf PyPI hochladen kann. Kein Passwort und kein Token nötig ("Trusted Publishing").

1. Konto auf https://pypi.org anlegen und die Zwei-Faktor-Anmeldung einschalten.
2. https://pypi.org/manage/account/publishing/ öffnen, Abschnitt **"Add a new pending publisher"** → **GitHub**:
   - PyPI Project Name: `tokenmultimeter`
   - Owner: `Obeidax91`
   - Repository name: `Token-MultiMeter`
   - Workflow name: `publish-pypi.yml`
   - Environment name: `pypi`
3. Auf GitHub im Repo: **Settings → Environments → New environment** → Name `pypi` → anlegen.
4. Release veröffentlichen (oder unter **Actions → Publish to PyPI → Run workflow**).

Danach kann jeder installieren mit:

    pip install tokenmultimeter
