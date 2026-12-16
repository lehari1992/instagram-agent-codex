#!/usr/bin/env python3
"""Local queue and experiment ledger for the Instagram API with Instagram Login."""

import argparse
import json
import math
import os
import re
import socket
import ssl
import sqlite3
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from getpass import getpass
from pathlib import Path
from statistics import median
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener

DAY = 86_400
WINDOWS = {24: 30, 72: 84, 168: 192}
METRICS = (
    "views", "reach", "shares", "saved", "likes", "comments",
    "ig_reels_avg_watch_time", "reels_skip_rate",
)
PROFILE_FIELDS = "user_id,username,account_type,followers_count,media_count"


class GrowthError(Exception):
    pass


class MetaError(GrowthError):
    def __init__(self, status=None, code=None, subcode=None, *, reason=None):
        self.status = status
        self.code = code
        super().__init__(reason or
            f"Meta request failed (HTTP {status or 'unknown'}, code {code or '-'}, "
            f"subcode {subcode or '-'})."
        )

    @property
    def rejected(self):
        return self.status in (400, 401, 403, 404) and self.code is not None


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def now():
    return int(datetime.now(timezone.utc).timestamp())


def iso(stamp):
    return datetime.fromtimestamp(stamp, timezone.utc).isoformat()


def json_string(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def media_id(value):
    if isinstance(value, bool) or not re.fullmatch(r"[0-9]{1,32}", str(value)):
        raise GrowthError("Expected a numeric Meta account, container, or media ID.")
    return str(value)


def rows(payload):
    if isinstance(payload.get("data"), list):
        return payload["data"]
    return [payload]


def number(value):
    if type(value) is int or (type(value) is float and math.isfinite(value)):
        return value
    return None


def verified_tls():
    ctx = ssl.create_default_context()
    if (sys.platform == 'darwin' and not ctx.cert_store_stats()['x509_ca']
            and not os.environ.get('SSL_CERT_FILE') and not os.environ.get('SSL_CERT_DIR')):
        if Path('/etc/ssl/cert.pem').is_file():
            ctx.load_verify_locations(cafile='/etc/ssl/cert.pem')
        else:
            try:
                import certifi
            except ImportError:
                raise GrowthError('Python nema dostupne CA sertifikate.') from None
            ctx.load_verify_locations(cafile=certifi.where())
    return ctx


def network_message(exc):
    cause = getattr(exc, 'reason', exc)
    if isinstance(cause, ssl.SSLCertVerificationError):
        return 'Meta: provjera TLS sertifikata nije uspjela. Veza je zaustavljena.'
    if isinstance(cause, ssl.SSLError):
        return 'Meta: TLS veza nije uspostavljena.'
    if isinstance(cause, socket.gaierror):
        return 'Meta: DNS ne može da pronađe adresu servera.'
    if isinstance(cause, TimeoutError):
        return 'Meta: isteklo je vrijeme za odgovor. Provjeri mrežnu vezu ili VPN.'
    if isinstance(cause, ValueError):
        return 'Meta: odgovor nije ispravan JSON.'
    return 'Meta: mrežna veza nije uspjela. Provjeri mrežu ili VPN.'


class Meta:
    graph_host = "https://graph.instagram.com"
    def __init__(self, token):
        if not token or any(ch.isspace() for ch in token):
            raise GrowthError("Set a valid Instagram User access token.")
        self.token = token
        self.version = os.environ.get("IG_GRAPH_VERSION", "v27.0")
        if not re.fullmatch(r"v[0-9]+\.[0-9]+", self.version):
            raise GrowthError("IG_GRAPH_VERSION must look like v27.0.")
        self.opener = build_opener(NoRedirect(), HTTPSHandler(context=verified_tls()))

    def request(self, path, params=None, body=None, versioned=True):
        version = "/" + self.version if versioned else ""
        url = self.graph_host + version + "/" + path
        if params:
            url += "?" + urlencode(params)
        request = Request(url, headers={"Authorization": f"Bearer {self.token}"})
        if body is not None:
            request.add_header("Content-Type", "application/json")
            request.data = json_string(body).encode("utf-8")
        try:
            for attempt in range(2):
                try:
                    with self.opener.open(request, timeout=25) as response:
                        payload = json.load(response)
                    break
                except (URLError, OSError) as exc:
                    if attempt or body is not None or not isinstance(
                            getattr(exc, 'reason', exc), (TimeoutError, ConnectionResetError)):
                        raise
        except HTTPError as error:
            with error:
                try:
                    detail = json.load(error).get("error", {})
                except (ValueError, AttributeError):
                    detail = {}
            if not isinstance(detail, dict):
                detail = {}
            raise MetaError(error.code, number(detail.get("code")), number(detail.get("error_subcode"))) from None
        except (URLError, OSError, ValueError) as exc:
            raise MetaError(reason=network_message(exc)) from None
        if not isinstance(payload, dict):
            raise MetaError()
        return payload

    def profile(self):
        items = rows(self.request("me", {"fields": PROFILE_FIELDS}))
        if len(items) != 1 or not items[0].get("username"):
            raise GrowthError("Meta did not identify a single Instagram professional account.")
        profile = items[0]
        profile["id"] = media_id(profile.get("user_id"))
        return profile

    def quota(self, account):
        items = rows(self.request(f"{account}/content_publishing_limit",
                                  {"fields": "quota_usage,config"}))
        result = items[0] if items else {}
        usage = number(result.get("quota_usage"))
        limit = number((result.get("config") or {}).get("quota_total"))
        if usage is None:
            raise GrowthError("Meta did not return publishing quota usage.")
        return usage, 100 if limit is None else limit

    def create(self, account, plan):
        body = {"media_type": "REELS", "video_url": plan["video_url"], "caption": plan["caption"]}
        if plan["mode"] == "trial":
            body["trial_params"] = {"graduation_strategy": "MANUAL"}
        else:
            body["share_to_feed"] = True
        return media_id(self.request(f"{account}/media", body=body).get("id"))

    def container(self, container):
        return self.request(container, {"fields": "status_code"}).get("status_code")

    def publish(self, account, container):
        return media_id(self.request(f"{account}/media_publish", body={"creation_id": container}).get("id"))

    def insights(self, reel):
        endpoint = f"{reel}/insights"
        try:
            result = rows(self.request(endpoint, {"metric": ",".join(METRICS)}))
        except MetaError as error:
            if error.code != 100:
                raise
            result = []
            for metric in METRICS:
                try:
                    result.extend(rows(self.request(endpoint, {"metric": metric})))
                except MetaError as metric_error:
                    if metric_error.code != 100:
                        raise
        values = dict.fromkeys(METRICS)
        for row in result:
            name = row.get("name")
            if name not in values:
                continue
            points = row.get("values") or []
            total = row.get("total_value") or {}
            value = points[-1].get("value") if points else total.get("value")
            values[name] = number(value)
        return values

    def catalog(self, account):
        result = self.request(f"{account}/media", {
            "fields": "id,media_product_type,permalink,timestamp", "limit": 25,
        })
        return [item for item in rows(result) if item.get("media_product_type") == "REELS"]


@contextmanager
def private_db(path):
    fd = os.open(path, os.O_CREAT | os.O_WRONLY, 0o600)
    os.close(fd)
    db = sqlite3.connect(path, timeout=3)
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()


@contextmanager
def runner_lock(folder):
    with private_db(folder / "runner.sqlite3") as db:
        try:
            db.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError as error:
            if "locked" not in str(error):
                raise
            raise GrowthError("Another Instagram operation is running in this workspace.") from None
        yield


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS reels (
            key TEXT PRIMARY KEY, plan TEXT NOT NULL, state TEXT NOT NULL,
            container TEXT, media TEXT UNIQUE, attempted INTEGER, published INTEGER
        );
        CREATE TABLE IF NOT EXISTS snapshots (
            reel TEXT NOT NULL, window INTEGER NOT NULL, captured INTEGER NOT NULL,
            values_json TEXT NOT NULL, PRIMARY KEY (reel, window)
        );
        CREATE TABLE IF NOT EXISTS retention (
            reel TEXT NOT NULL, captured INTEGER NOT NULL, points TEXT NOT NULL,
            PRIMARY KEY (reel, captured)
        );
        CREATE TABLE IF NOT EXISTS profiles (
            day TEXT PRIMARY KEY, captured INTEGER NOT NULL, followers INTEGER
        );
    """)


def setting(db, key, default=None):
    row = db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(db, key, value):
    db.execute("INSERT OR REPLACE INTO settings VALUES (?, ?)", (key, str(value)))


def credential(account):
    folder = Path(os.environ.get("IG_GROWTH_CREDENTIALS_DIR",
                                 str(Path.home() / ".config" / "lehari-instagram-growth"))).expanduser()
    return folder / (media_id(account) + ".token")


def save_token(path, token):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(token)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def read_client(db):
    account = setting(db, "account")
    if not account:
        raise GrowthError("Connect a Creator or Business account first with connect --username HANDLE.")
    token = os.environ.get("IG_ACCESS_TOKEN")
    if not token:
        path = credential(account)
        if not path.exists():
            raise GrowthError("No credential for this account on this machine. Run connect again.")
        token = path.read_text(encoding="utf-8").strip()
    api = Meta(token)
    profile = api.profile()
    if account != profile["id"]:
        raise GrowthError("The token belongs to another Instagram account.")
    save_profile(db, profile)
    return api, profile


def save_profile(db, profile):
    captured = now()
    followers = number(profile.get("followers_count"))
    with db:
        set_setting(db, "username", profile["username"])
        if followers is not None:
            db.execute("INSERT OR IGNORE INTO settings VALUES ('baseline_followers', ?)", (str(followers),))
        db.execute("""INSERT INTO profiles VALUES (?, ?, ?)
                      ON CONFLICT(day) DO UPDATE SET captured = excluded.captured,
                      followers = COALESCE(excluded.followers, profiles.followers)""",
                   (iso(captured)[:10], captured, followers))


def connect(db, username, environment):
    username = username.strip().lstrip("@")
    if not re.fullmatch(r"[A-Za-z0-9_.]{1,30}", username):
        raise GrowthError("Enter the exact Instagram username.")
    if not environment and not sys.stdin.isatty():
        raise GrowthError("Run connect in your own terminal, or use --env with a securely injected token.")
    token = os.environ.get("IG_ACCESS_TOKEN", "") if environment else getpass("Instagram User access token: ")
    profile = Meta(token.strip()).profile()
    if profile["username"].casefold() != username.casefold():
        raise GrowthError(f"Meta returned @{profile['username']}. Expected @{username}.")
    if setting(db, "account", profile["id"]) != profile["id"]:
        raise GrowthError("This workspace belongs to another account. Use a different workspace.")
    if not environment:
        save_token(credential(profile["id"]), token.strip())
    with db:
        set_setting(db, "account", profile["id"])
        save_profile(db, profile)
    return profile


def refresh(api, profile):
    if os.environ.get("IG_ACCESS_TOKEN"):
        raise GrowthError("Rotate externally injected tokens in the environment that supplies them.")
    result = api.request("refresh_access_token", {
        "grant_type": "ig_refresh_token", "access_token": api.token,
    }, versioned=False)
    token = result.get("access_token")
    if not token:
        raise GrowthError("Meta did not return a refreshed token.")
    save_token(credential(profile["id"]), token)
    return {"username": profile["username"], "expires_in_seconds": result.get("expires_in")}


def file_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise GrowthError("Could not read a valid UTF-8 JSON file.") from None


def read_plan(source):
    required = ("key", "title", "experiment", "variable", "variant", "hypothesis", "pillar",
                "mode", "caption", "video_url", "scheduled_at", "duration_seconds")
    if not isinstance(source, dict) or set(source) != set(required):
        raise GrowthError("A Reel JSON needs exactly these fields: " + ", ".join(required))
    for field in required[:-1]:
        if not isinstance(source[field], str) or not source[field].strip():
            raise GrowthError(f"{field} must be a nonempty string.")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,59}", source["key"]):
        raise GrowthError("Use a short lowercase Reel key with letters, numbers, or hyphens.")
    url = urlsplit(source["video_url"])
    if url.scheme != "https" or not url.hostname or url.username or url.password or url.fragment:
        raise GrowthError("Use a direct HTTPS video URL Meta can retrieve.")
    if source["mode"] not in {"trial", "public"} or len(source["caption"]) > 2200:
        raise GrowthError("Use trial or public mode and a caption of at most 2200 characters.")
    duration = number(source["duration_seconds"])
    if duration is None or duration < 3:
        raise GrowthError("Enter a duration of at least three seconds.")
    due = datetime.fromisoformat(source["scheduled_at"].replace("Z", "+00:00"))
    if due.utcoffset() is None:
        raise GrowthError("Use an ISO 8601 scheduled_at timestamp with a time zone offset.")
    source["scheduled_at"] = iso(int(due.timestamp()))
    return source


def queue(db, plan):
    with db:
        saved = db.execute(
            """INSERT INTO reels (key, plan, state) VALUES (?, ?, 'draft')
               ON CONFLICT(key) DO UPDATE SET plan = excluded.plan WHERE reels.state = 'draft'""",
            (plan["key"], json_string(plan)),
        )
    if not saved.rowcount:
        raise GrowthError("That key belongs to a reviewed item. Use a new key for a new version.")
    return {"key": plan["key"], "state": "draft"}


def reel_row(db, key):
    row = db.execute("SELECT * FROM reels WHERE key = ?", (key,)).fetchone()
    if row is None:
        raise GrowthError(f"Unknown Reel key: {key}")
    return row


def public_reel(row):
    plan = json.loads(row["plan"])
    source = urlsplit(plan.pop("video_url"))
    plan["video_host"] = source.hostname
    for field in ("state", "media", "container", "published"):
        plan[field] = row[field]
    return plan


def change_state(db, key, old, new):
    with db:
        saved = db.execute("UPDATE reels SET state = ? WHERE key = ? AND state = ?", (new, key, old))
        if not saved.rowcount:
            raise GrowthError(f"Cannot move {key} from {old} to {new}.")
    return {"key": key, "state": new}


def publish_update(db, key, media, published):
    with db:
        db.execute("UPDATE reels SET state = 'published', media = ?, published = ? WHERE key = ?",
                   (media, published, key))


def link(db, api, profile, key, reel):
    row = reel_row(db, key)
    if row["state"] not in ("publishing", "needs-media-id"):
        raise GrowthError("Link applies to a Reel after an uncertain publish response.")
    reel = media_id(reel)
    info = api.request(reel, {"fields": "id,owner,media_product_type,timestamp"})
    owner = info.get("owner")
    if isinstance(owner, dict):
        owner = owner.get("id")
    if str(owner) != profile["id"] or info.get("media_product_type") != "REELS":
        raise GrowthError("Meta did not verify this Reel belongs to the connected account.")
    published = int(datetime.fromisoformat(info["timestamp"]).timestamp())
    if published < row["attempted"] - 120:
        raise GrowthError("This Reel predates the publish attempt. Check the media ID.")
    if db.execute("SELECT 1 FROM reels WHERE media = ?", (reel,)).fetchone():
        raise GrowthError("This media ID is already tracked.")
    publish_update(db, key, reel, published)
    return {"key": key, "state": "published", "media": reel}


def publishing_count(db, timestamp):
    return db.execute("""
        SELECT count(*) FROM reels WHERE attempted > ?
          AND state IN ('publishing', 'needs-media-id', 'published')
    """, (timestamp - DAY,)).fetchone()[0]


def live_run(db, api, account, timestamp):
    cap = int(setting(db, "cap", 2))
    events = []
    for row in db.execute(
        """SELECT * FROM reels WHERE state IN ('approved', 'processing', 'publishing')
           ORDER BY CASE state WHEN 'publishing' THEN 0 WHEN 'processing' THEN 1 ELSE 2 END,
                    json_extract(plan, '$.scheduled_at'), key"""
    ).fetchall():
        key = row["key"]
        plan = json.loads(row["plan"])
        if int(datetime.fromisoformat(plan["scheduled_at"]).timestamp()) > timestamp:
            continue
        if row["state"] in ("processing", "publishing"):
            status = api.container(row["container"])
            if status == "PUBLISHED":
                events.append(change_state(db, key, row["state"], "needs-media-id"))
                continue
            if status in ("ERROR", "EXPIRED"):
                events.append(change_state(db, key, row["state"], "failed"))
                continue
            if row["state"] == "publishing" or status != "FINISHED":
                continue
        used = publishing_count(db, now())
        if used >= cap:
            break
        if row["state"] == "approved":
            processing = db.execute("SELECT count(*) FROM reels WHERE state = 'processing'").fetchone()[0]
            if used + processing >= cap:
                break
        usage, limit = api.quota(account)
        if usage >= limit:
            break
        if row["state"] == "approved":
            change_state(db, key, "approved", "creating")
            try:
                container = api.create(account, plan)
            except MetaError as error:
                if error.rejected:
                    change_state(db, key, "creating", "failed")
                events.append({"key": key, "error": str(error)})
                if error.status == 429 or error.code in (4, 32, 190, 613):
                    break
                continue
            with db:
                db.execute("UPDATE reels SET state = 'processing', container = ? WHERE key = ?", (container, key))
            events.append({"key": key, "state": "processing"})
            continue
        attempted = now()
        with db:
            db.execute("UPDATE reels SET state = 'publishing', attempted = ? WHERE key = ?", (attempted, key))
        try:
            published_id = api.publish(account, row["container"])
        except MetaError as error:
            # Meta may have accepted the write. Only a later status read can settle it.
            events.append({"key": key, "state": "publishing", "error": str(error)})
            if error.status == 429 or error.code in (4, 32, 190, 613):
                break
            continue
        publish_update(db, key, published_id, now())
        events.append({"key": key, "state": "published", "media": published_id})
    return events


def capture(db, api, timestamp):
    events = []
    for row in db.execute("SELECT key, media, published FROM reels WHERE state = 'published'").fetchall():
        age = (timestamp - row["published"]) / 3600
        due = [window for window in WINDOWS if age >= window]
        if not due:
            continue
        window = max(due)
        snapshot = db.execute("SELECT 1 FROM snapshots WHERE reel = ? AND window = ?",
                              (row["key"], window)).fetchone()
        if snapshot:
            continue
        try:
            values = api.insights(row["media"])
        except MetaError as error:
            events.append({"key": row["key"], "window_hours": window, "error": str(error)})
            if error.status == 429 or error.code in (4, 32, 190, 613):
                break
            continue
        if all(value is None for value in values.values()):
            events.append({"key": row["key"], "window_hours": window, "status": "insights-unavailable"})
            continue
        with db:
            db.execute("INSERT INTO snapshots VALUES (?, ?, ?, ?)",
                       (row["key"], window, now(), json_string(values)))
        events.append({"key": row["key"], "window_hours": window})
    return events


def record_retention(db, key, payload):
    reel = reel_row(db, key)
    if reel["state"] != "published":
        raise GrowthError("Retention points need a published Reel in the ledger.")
    if not isinstance(payload, dict) or set(payload) != {"captured_at", "points"}:
        raise GrowthError("Use captured_at and points in the retention JSON.")
    if not isinstance(payload["captured_at"], str):
        raise GrowthError("Use an ISO 8601 capture timestamp.")
    captured = datetime.fromisoformat(payload["captured_at"].replace("Z", "+00:00"))
    if captured.utcoffset() is None:
        raise GrowthError("Retention captured_at needs a time zone offset.")
    stamp = int(captured.timestamp())
    if stamp < reel["published"] or stamp > now():
        raise GrowthError("Capture time must fall between publishing and now.")
    points = payload["points"]
    if not isinstance(points, list) or len(points) < 2:
        raise GrowthError("Supply two or more observed retention points.")
    duration = json.loads(reel["plan"])["duration_seconds"]
    previous = -1
    for point in points:
        if not isinstance(point, dict) or set(point) != {"second", "percent"}:
            raise GrowthError("Each point needs second and percent.")
        second, percent = number(point["second"]), number(point["percent"])
        if second is None or not (0 <= second <= duration and second > previous) or percent is None or not 0 <= percent <= 100:
            raise GrowthError("Use increasing seconds within the Reel and percentages from 0 to 100.")
        previous = second
    with db:
        db.execute("INSERT OR REPLACE INTO retention VALUES (?, ?, ?)", (key, stamp, json_string(points)))
    return {"key": key, "recorded_points": len(points)}


def ratio(numerator, denominator, scale=1):
    if numerator is None or denominator is None or denominator <= 0:
        return None
    return round(numerator * scale / denominator, 2)


def add_repurpose_signals(reels):
    published = sorted((reel for reel in reels if reel["published"]), key=lambda reel: reel["published"])
    for reel in published:
        peers = [
            prior for prior in published
            if prior["published"] < reel["published"] and prior["mode"] == reel["mode"]
            and 0.75 * reel["duration_seconds"] <= prior["duration_seconds"] <= 1.25 * reel["duration_seconds"]
            and prior["experiment"] != reel["experiment"]
        ]
        for snapshot in reel["snapshots"]:
            comparable = [
                item for prior in peers for item in prior["snapshots"]
                if item["within_window"] and item["window_hours"] == snapshot["window_hours"]
                and (item["metrics"]["views"] or 0) > 0
            ][-15:]
            views = snapshot["metrics"]["views"]
            reach = snapshot["metrics"]["reach"] or 0
            snapshot["prior_comparable_reels"] = len(comparable)
            snapshot["views_vs_recent_median"] = None
            snapshot["repurpose_candidate"] = False
            if not snapshot["within_window"] or len(comparable) < 5 or views is None:
                continue
            typical_views = median(item["metrics"]["views"] for item in comparable)
            snapshot["views_vs_recent_median"] = ratio(views, typical_views)
            signals = []
            for field in ("shares_per_1000_reached", "saves_per_1000_reached"):
                prior_rates = [item[field] for item in comparable if item[field] is not None]
                current_rate = snapshot[field]
                if len(prior_rates) >= 5 and current_rate is not None and current_rate > 0:
                    signals.append(current_rate >= median(prior_rates))
            snapshot["repurpose_candidate"] = views >= 2 * typical_views and reach >= 500 and any(signals)


def report(db):
    profiles = db.execute("SELECT * FROM profiles WHERE followers IS NOT NULL ORDER BY captured").fetchall()
    baseline = int(setting(db, "baseline_followers")) if profiles else None
    latest = profiles[-1]["followers"] if profiles else None
    reels = []
    for row in db.execute("SELECT * FROM reels ORDER BY key"):
        result = public_reel(row)
        result.pop("caption")
        result["snapshots"] = []
        for saved in db.execute("SELECT * FROM snapshots WHERE reel = ? ORDER BY window", (row["key"],)):
            metrics = json.loads(saved["values_json"])
            age = round((saved["captured"] - row["published"]) / 3600, 2)
            window = saved["window"]
            result["snapshots"].append({
                "window_hours": window, "actual_age_hours": age, "within_window": age <= WINDOWS[window],
                "metrics": metrics, "shares_per_1000_reached": ratio(metrics["shares"], metrics["reach"], 1000),
                "saves_per_1000_reached": ratio(metrics["saved"], metrics["reach"], 1000),
                "average_watch_percent": ratio(metrics["ig_reels_avg_watch_time"], result["duration_seconds"], 0.1),
                "boost_review_threshold_reached": (metrics["views"] is not None and metrics["views"] >= 100_000),
            })
        result["observed_retention"] = [
            {"captured_at": iso(saved["captured"]), "points": json.loads(saved["points"])}
            for saved in db.execute("SELECT * FROM retention WHERE reel = ? ORDER BY captured", (row["key"],))
        ]
        reels.append(result)
    add_repurpose_signals(reels)
    return {
        "username": setting(db, "username"), "follower_goal": 100_000,
        "baseline_followers": baseline, "latest_followers": latest,
        "net_new_followers": latest - baseline if latest is not None else None,
        "remaining_to_goal": max(0, 100_000 - latest) if latest is not None else None,
        "daily_publish_cap": int(setting(db, "cap", 2)), "reels": reels,
    }


def parser():
    root = argparse.ArgumentParser(description=__doc__)
    root.add_argument("--workspace", type=Path, default=Path("instagram-workspace/.growth"))
    commands = root.add_subparsers(dest="command", required=True)
    connection = commands.add_parser("connect", help="Verify and bind a professional Instagram account")
    connection.add_argument("--username", required=True)
    connection.add_argument("--env", action="store_true", help="Read IG_ACCESS_TOKEN without saving it")
    for name in ("status", "report", "catalog", "refresh"):
        commands.add_parser(name)
    draft = commands.add_parser("queue")
    draft.add_argument("file", type=Path)
    for name in ("preview", "approve", "cancel"):
        commands.add_parser(name).add_argument("key")
    cap = commands.add_parser("cap")
    cap.add_argument("count", type=int, choices=range(1, 11))
    run = commands.add_parser("run", help="Update Insights and optionally publish approved items")
    run.add_argument("--publish", action="store_true")
    commands.add_parser("insights").add_argument("media")
    retention = commands.add_parser("retention", help="Import observed points from an Instagram retention chart")
    retention.add_argument("key")
    retention.add_argument("file", type=Path)
    recovery = commands.add_parser("link")
    recovery.add_argument("key")
    recovery.add_argument("media")
    return root


def dispatch(db, args):
    command = args.command
    if command == "connect":
        return connect(db, args.username, args.env)
    if command == "report":
        return report(db)
    if command == "queue":
        return queue(db, read_plan(file_json(args.file)))
    if command == "preview":
        return public_reel(reel_row(db, args.key))
    if command == "retention":
        return record_retention(db, args.key, file_json(args.file))
    if command == "cap":
        with db:
            set_setting(db, "cap", args.count)
        return {"daily_publish_cap": args.count}
    if command == "approve":
        if not setting(db, "account"):
            raise GrowthError("Connect the target account before approving any Reel.")
        return change_state(db, args.key, "draft", "approved")
    if command == "cancel":
        current = reel_row(db, args.key)["state"]
        if current not in ("draft", "approved", "creating", "processing", "failed"):
            raise GrowthError("This Reel has already been sent for publishing.")
        return change_state(db, args.key, current, "cancelled")
    api, profile = read_client(db)
    if command == "status":
        return profile
    if command == "refresh":
        return refresh(api, profile)
    if command == "catalog":
        return api.catalog(profile["id"])
    if command == "insights":
        return api.insights(media_id(args.media))
    if command == "link":
        return link(db, api, profile, args.key, args.media)
    events = live_run(db, api, profile["id"], now()) if args.publish else []
    return {"username": profile["username"], "publishing": events, "insights": capture(db, api, now())}


def main():
    args = parser().parse_args()
    try:
        folder = args.workspace.expanduser()
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        with runner_lock(folder), private_db(folder / "growth.sqlite3") as db:
            initialize(db)
            result = dispatch(db, args)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (GrowthError, OSError, sqlite3.Error, ValueError) as error:
        message = str(error) if isinstance(error, GrowthError) else "Invalid input or inaccessible local workspace."
        print(message, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
