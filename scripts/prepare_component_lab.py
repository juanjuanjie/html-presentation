"""Bundle the small UI library shell in the Pages artifact to avoid startup requests."""
from pathlib import Path
import re
import sys


def prepare(root):
    page = root / "component-lab.html"
    html = page.read_text(encoding="utf-8")
    stylesheet = '<link rel="stylesheet" href="assets/component-lab.css">'
    if html.count(stylesheet) != 1:
        raise ValueError("Expected the component library stylesheet")
    css = (root / "assets/component-lab.css").read_text(encoding="utf-8")
    html = html.replace(stylesheet, f"<style>\n{css}\n</style>")
    for name in ("logo-library.js", "motion-library.js", "component-lab.js"):
        path = "assets/" + name
        script = (root / path).read_text(encoding="utf-8")
        # An HTML example in a JavaScript string must not close the outer script.
        script = re.sub(r"</script", lambda match: r"<\/" + match[0][2:], script, flags=re.I)
        tag = rf'<script src="{re.escape(path)}(?:\?[^"]*)?"></script>'
        html, count = re.subn(tag, lambda _: f"<script>\n{script}\n</script>", html)
        if count != 1:
            raise ValueError(f"Expected one script tag for {name}, found {count}")
    page.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
