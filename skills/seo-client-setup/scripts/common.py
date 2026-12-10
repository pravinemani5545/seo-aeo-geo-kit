"""Shared helpers for the seo-client-setup scripts.

Rules every script follows:
- Secrets come from the environment or ~/.env, and the claude-seo config, and are never printed.
  Everything that reaches stdout goes through emit(), which redacts any
  secret value it finds.
- The claude-seo config (~/.config/claude-seo/google-api.json) keeps the
  format the existing seo-google scripts read, including the `sites` map.
- Who "we" are (access email, our accounts, client folders) comes from the
  agency file, ~/.config/seo-aeo-geo-kit/agency.json. It holds no secrets.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

HOME = Path.home()
ENV_PATH = HOME / ".env"
CONFIG_DIR = Path(os.environ.get("CLAUDE_SEO_PROFILE_DIR") or HOME / ".config" / "claude-seo")
CONFIG_PATH = CONFIG_DIR / "google-api.json"
AGENCY_PATH = Path(os.environ.get("SEO_KIT_AGENCY") or HOME / ".config" / "seo-aeo-geo-kit" / "agency.json")
# The operator's private notes on where every key and login lives. Kept outside the skill
# folder so no reinstall, update or plugin upgrade can replace it.
FACTS_PATH = HOME / ".config" / "seo-aeo-geo-kit" / "setup-facts.md"
# This skill's own folder, and the skills folder it sits in (the kit's other skills are siblings
# however the kit was installed: install.sh, `npx skills add`, or as a Claude Code plugin).
SKILL_DIR = Path(__file__).resolve().parents[1]
KIT_SKILLS_DIR = SKILL_DIR.parent
CLAUDE_DIR = Path(os.environ.get("CLAUDE_CONFIG_DIR") or HOME / ".claude")


def _plugin_roots() -> list[Path]:
    """Install folders of the Claude Code plugins on this machine, newest first."""
    roots: list[tuple[str, Path]] = []
    try:
        data = json.loads((CLAUDE_DIR / "plugins" / "installed_plugins.json").read_text(encoding="utf-8"))
        for entries in (data.get("plugins") or {}).values():
            for entry in entries if isinstance(entries, list) else [entries]:
                if isinstance(entry, dict) and entry.get("installPath"):
                    roots.append((str(entry.get("lastUpdated") or ""), Path(entry["installPath"])))
    except (OSError, ValueError, AttributeError):
        pass
    return [path for _, path in sorted(roots, key=lambda r: r[0], reverse=True)]


def find_skill(name: str) -> Path | None:
    """A skill's folder wherever it is installed: next to this kit, in ~/.claude/skills,
    or inside an installed plugin. None when it isn't installed."""
    for base in [KIT_SKILLS_DIR, CLAUDE_DIR / "skills"] + [root / "skills" for root in _plugin_roots()]:
        if (base / name / "SKILL.md").is_file():
            return base / name
    return None


# claude-seo's scripts (its Google tooling, the DataForSEO budget tool, the runtime launcher).
SEO_SCRIPTS = (find_skill("seo") or CLAUDE_DIR / "skills" / "seo") / "scripts"


def shell_env() -> dict[str, str]:
    """The environment as the user's own shell has it, for starting other tools.

    `uv run` puts a throwaway virtual environment first on PATH. claude-seo's launcher takes the
    first python3 it finds and treats a different one as "python changed", so started from here it
    would call a healthy runtime broken. This drops the virtual environment from PATH again."""
    env = dict(os.environ)
    venv = env.pop("VIRTUAL_ENV", None)
    drop = set()
    if sys.prefix != sys.base_prefix:                  # running inside a virtual environment: its folder goes
        drop.add(str(Path(sys.executable).parent))
    if venv:
        drop |= {str(Path(venv) / "bin"), str(Path(venv) / "Scripts")}
    env["PATH"] = os.pathsep.join(p for p in env.get("PATH", "").split(os.pathsep) if p and p not in drop)
    return env


def load_agency() -> dict:
    """The agency file as a dict, or {} when it's missing or unreadable."""
    try:
        data = json.loads(AGENCY_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


AGENCY = load_agency()

# The login clients add to their tools (Search Console, GA4, Bing, Tag Manager).
ACCESS_EMAIL = (AGENCY.get("access_email") or "").strip()

# The example file's stand-ins. A file that still holds one has not been filled in for that field.
EXAMPLE_VALUES = ("Acme SEO", "Your Name")


def own_value(key: str, agency: dict | None = None) -> str:
    """A text value from the agency file, or "" when it is missing or still the example's stand-in."""
    value = str((AGENCY if agency is None else agency).get(key) or "").strip()
    return "" if value in EXAMPLE_VALUES else value

# The Bing Webmaster Tools login that owns BING_WEBMASTER_API_KEY (defaults to the access email).
BING_LOGIN = (AGENCY.get("bing_login") or ACCESS_EMAIL).strip()

# Where client folders live. Own sites are found by --folder.
CLIENT_ROOTS = [Path(os.path.expanduser(p)) for p in AGENCY.get("client_roots") or []]

# Accounts that belong to us. Anything else with access to a client's tools
# is reported for review (it may be the client's own staff, or a stray user).
# The service account is added where it's used (see service_account_email()).
OUR_ACCOUNTS = {a.strip().lower() for a in AGENCY.get("our_accounts") or [] if a.strip()}
OUR_ACCOUNTS |= {e.lower() for e in (ACCESS_EMAIL, BING_LOGIN) if e}

GSC_SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"
GA_SCOPE = "https://www.googleapis.com/auth/analytics.readonly"


# ---------------------------------------------------------------- env and secrets

# The kit's own keys. Each is read from the environment when set there, else from ~/.env.
KEY_NAMES = ("DATAFORSEO_USERNAME", "DATAFORSEO_PASSWORD", "BING_WEBMASTER_API_KEY", "MOZ_API_KEY",
             "PIXABAY_API_KEY", "GEMINI_API_KEY")


def read_env() -> dict[str, str]:
    """Return NAME -> value: everything in ~/.env (export lines or plain NAME=value), with the
    kit's own keys taken from the environment when they are set there."""
    values = _read_env_file()
    for name in KEY_NAMES:
        if os.environ.get(name):
            values[name] = os.environ[name]
    return values


def _read_env_file() -> dict[str, str]:
    values: dict[str, str] = {}
    if not ENV_PATH.exists():
        return values
    for raw in ENV_PATH.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):]
        if "=" not in line:
            continue
        name, value = line.split("=", 1)
        name = name.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            values[name] = value
    return values


# Names in ~/.env whose values are secrets. A login name, an email or a folder kept in the same file is not.
SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|PRIVATE|AUTH|SESSION|COOKIE", re.I)


TOKEN_SHAPED = re.compile(r"(?=.*[A-Za-z])(?=.*\d)[A-Za-z0-9_\-+=.]{20,}")   # long, unbroken, letters and digits


def _secret_values() -> list[str]:
    """Values to keep out of anything printed: those stored under a secret-sounding name, and any other
    value in ~/.env that is shaped like a token. An email, a login name or a folder is left readable."""
    secrets = [v for k, v in read_env().items() if len(v) >= 8 and (SECRET_NAME.search(k) or TOKEN_SHAPED.fullmatch(v))]
    cfg = load_config()
    for key in ("api_key", "client_secret"):
        if isinstance(cfg.get(key), str) and len(cfg[key]) >= 8:
            secrets.append(cfg[key])
    return sorted(set(secrets), key=len, reverse=True)


def redact(obj):
    """Replace any known secret value inside strings with <redacted>."""
    secrets = _secret_values()

    def clean(value):
        if isinstance(value, str):
            for secret in secrets:
                if secret in value:
                    value = value.replace(secret, "<redacted>")
            return re.sub(r"(apikey|api_key|key|password)=([^&\s\"']+)", r"\1=<redacted>", value, flags=re.I)
        if isinstance(value, dict):
            return {k: clean(v) for k, v in value.items()}
        if isinstance(value, list):
            return [clean(v) for v in value]
        return value

    return clean(obj)


def emit(obj, as_json: bool, render=None) -> None:
    """Print a result, redacted. JSON when asked, else render(obj) text."""
    safe = redact(obj)
    if as_json or render is None:
        print(json.dumps(safe, indent=2, default=str))
    else:
        print(render(safe))


# ---------------------------------------------------------------- claude-seo config

def load_config() -> dict:
    try:
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def save_config(cfg: dict) -> str:
    """Back up once per day, then write atomically with 0600 permissions."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    backup = CONFIG_PATH.with_name(f"{CONFIG_PATH.name}.bak-{dt.date.today().isoformat()}")
    if CONFIG_PATH.exists() and not backup.exists():
        shutil.copy2(CONFIG_PATH, backup)
        os.chmod(backup, 0o600)
    fd, tmp = tempfile.mkstemp(dir=CONFIG_DIR, prefix=".google-api.", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, indent=2)
            fh.write("\n")
        os.chmod(tmp, 0o600)
        os.replace(tmp, CONFIG_PATH)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return str(backup) if backup.exists() else ""


def service_account_path() -> Path | None:
    raw = load_config().get("service_account_path")
    return Path(os.path.expanduser(raw)) if raw else None


def _service_account_field(name: str) -> str | None:
    """Read one public field of the key file; the file also holds a private key."""
    path = service_account_path()
    if not path or not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8")).get(name)
    except (OSError, json.JSONDecodeError):
        return None


def service_account_email() -> str | None:
    return _service_account_field("client_email")


def service_account_project() -> str | None:
    return _service_account_field("project_id")


def google_session(scopes: list[str]):
    """AuthorizedSession for the service account, or None if it isn't set up."""
    path = service_account_path()
    if not path or not path.exists():
        return None
    from google.auth.transport.requests import AuthorizedSession
    from google.oauth2 import service_account

    creds = service_account.Credentials.from_service_account_file(str(path), scopes=scopes)
    return AuthorizedSession(creds)


# ---------------------------------------------------------------- domains

def normalize_domain(value: str) -> str:
    """Bare hostname without www, lowercase: 'https://www.X.com/a' -> 'x.com'."""
    text = value.strip()
    if text.startswith("sc-domain:"):
        text = text[len("sc-domain:"):]
    host = urlsplit(text if "://" in text else f"//{text}").hostname
    if not host:
        raise ValueError(f"Not a domain or URL: {value!r}")
    host = host.rstrip(".").lower()
    return host[4:] if host.startswith("www.") else host


def host_of(url: str) -> str:
    try:
        return normalize_domain(url)
    except ValueError:
        return ""


# ---------------------------------------------------------------- folders

def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def client_folder_matches(name_or_domain: str) -> tuple[list[Path], list[Path]]:
    """(sure, similar) client folders for a slug, name or domain.

    Sure: the folder's slug is exactly the name, or its CLAUDE.md names the domain as a site.
    Similar: the slug only starts with the name ("arthur-law" for art.co). Those are offered to the
    user and never written to: one client's connection report must not land in another's folder."""
    wanted = _slug(name_or_domain.split(".")[0]) if "." in name_or_domain else _slug(name_or_domain)
    domain = ""
    if "." in name_or_domain:
        try:
            domain = normalize_domain(name_or_domain)
        except ValueError:
            domain = ""
    exact, by_domain, similar = [], [], []
    for root in CLIENT_ROOTS:
        if not root.exists():
            continue
        for folder in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith(("_", "."))):
            if _slug(folder.name) == wanted:
                exact.append(folder)
                continue
            if domain:
                claude_md = folder / "CLAUDE.md"
                # The domain as a site, not inside an email address such as you@example.com.
                pattern = re.compile(r"(?<![@\w.-])(www\.)?" + re.escape(domain) + r"(?![\w-])")
                try:
                    if claude_md.exists() and pattern.search(claude_md.read_text(encoding="utf-8", errors="ignore").lower()):
                        by_domain.append(folder)
                        continue
                except OSError:
                    pass
            if wanted and _slug(folder.name).startswith(wanted):
                similar.append(folder)
    return by_domain + exact if domain else exact + by_domain, similar


def find_client_folder(name_or_domain: str) -> Path | None:
    """The client folder for a slug, name or domain, when exactly one is a sure match. Otherwise None."""
    sure, _ = client_folder_matches(name_or_domain)
    return sure[0] if len(sure) == 1 else None


def today() -> str:
    return dt.date.today().isoformat()


def die(message: str, code: int = 1) -> None:
    print(json.dumps({"error": message}), file=sys.stderr)
    sys.exit(code)


# ---------------------------------------------------------------- what a page tells Google's crawler

ROBOTS_META = re.compile(r"<meta[^>]+name=[\"'](robots|googlebot)[\"'][^>]*>", re.I)
BLOCKING = ("noindex", "none", "nosnippet", "max-snippet:0")
VALUED = ("max-snippet", "max-image-preview", "max-video-preview", "unavailable_after")   # directives that carry a value


def directives(header: str, html: str) -> set[str]:
    """What applies to Google in an X-Robots-Tag header value and a page's robots and googlebot meta tags."""
    found, applies = [], True
    for part in header.split(","):
        named = re.match(r"\s*([a-z0-9_-]+)\s*:\s*(.*)", part, re.I)
        if named and named.group(1).lower() not in VALUED:      # "bingbot: noindex" is a rule for that crawler only
            applies, part = named.group(1).lower().startswith("google"), named.group(2)
        if applies:
            found.append(part)
    for tag in ROBOTS_META.finditer(html):
        content = re.search(r"content=[\"']([^\"']*)[\"']", tag.group(0), re.I)
        if content:
            found += content.group(1).split(",")
    return {d.strip().lower().replace(" ", "") for d in found if d.strip()}


def canonical_of(page: str) -> str | None:
    """The page's rel=canonical URL."""
    for tag in re.finditer(r"<link\b[^>]*>", page, re.I):
        if re.search(r"rel=[\"']?canonical[\"']?", tag.group(0), re.I):
            href = re.search(r"href=[\"']([^\"']+)[\"']", tag.group(0), re.I)
            return html.unescape(href.group(1)).strip() if href else None      # &amp; in the HTML is & in the URL
    return None
