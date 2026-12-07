import sys
import os
import math
import time
import datetime
import json
import base64
import requests

# ── Terminal colour support ───────────────────────────────────────
# Enable ANSI/true-colour sequences on Windows terminals. If the
# output is redirected or the console cannot support ANSI, use clean
# plain text instead of printing escape-code garbage.
ANSI_ENABLED = True
if os.name == "nt":
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        stdout_handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint()
        if not stdout_handle or not kernel32.GetConsoleMode(stdout_handle, ctypes.byref(mode)):
            ANSI_ENABLED = False
        elif not kernel32.SetConsoleMode(stdout_handle, mode.value | 0x0004):
            ANSI_ENABLED = False  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
    except Exception:
        ANSI_ENABLED = False

RESET = "\033[0m" if ANSI_ENABLED else ""
BOLD  = "\033[1m" if ANSI_ENABLED else ""
DIM   = "\033[2m" if ANSI_ENABLED else ""

def rgb(r, g, b):
    return f"\033[38;2;{r};{g};{b}m" if ANSI_ENABLED else ""

DK  = rgb(95, 165, 220)
ERR = rgb(220, 60,  60)

def metal(text):
    length = max(len(text), 1)
    out = ""
    for i, ch in enumerate(text):
        t      = i / length
        wave   = math.sin(t * math.pi * 2.2) * 0.5 + 0.5
        shine  = math.sin(t * math.pi * 1.1 + 0.8) * 0.3 + 0.3
        factor = 0.45 + wave * 0.55
        sheen  = shine * 80
        r = min(255, int(30  * factor + sheen * 0.3))
        g = min(255, int(200 * factor + sheen))
        b = min(255, int(60  * factor + sheen * 0.3))
        out += f"\033[38;2;{r};{g};{b}m{ch}"
    return out + RESET

def M(text):  return BOLD + metal(text) + RESET
def D(text):  return DK + DIM + text + RESET
def E(text):  return ERR + BOLD + text + RESET

def yesno(prompt):
    val = input("  " + M(prompt + " (y/n): ")).strip().lower()
    return val == "y"

def banner():
    os.system("cls" if os.name == "nt" else "clear")
    print("")
    print("  " + M("╔" + "═" * 66 + "╗"))
    print("  " + M("║") + "  " + M("ＮＯＸ  ＤＣ  ＳＶ  ＣＬＯＮＮＥＲ") + " " * 18 + M("║"))
    print("  " + M("║") + "  " + D("-by vntrx.exe") + " " * 48 + M("║"))
    print("  " + M("╚" + "═" * 66 + "╝"))
    print("")

# ── API ───────────────────────────────────────────────────────────
API = "https://discord.com/api/v10"

def user_hdrs(token):
    return {
        "Authorization": token,
        "Content-Type":  "application/json",
        "User-Agent":    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "X-Super-Properties": "eyJvcyI6IldpbmRvd3MiLCJicm93c2VyIjoiQ2hyb21lIiwiZGV2aWNlIjoiIiwic3lzdGVtX2xvY2FsZSI6ImVuLVVTIiwiYnJvd3Nlcl91c2VyX2FnZW50IjoiTW96aWxsYS81LjAgKFdpbmRvd3MgTlQgMTAuMDsgV2luNjQ7IHg2NCkgQXBwbGVXZWJLaXQvNTM3LjM2IChLSFRNTCwgbGlrZSBHZWNrbykgQ2hyb21lLzEyMC4wLjAuMCBTYWZhcmkvNTM3LjM2IiwiYnJvd3Nlcl92ZXJzaW9uIjoiMTIwLjAuMC4wIiwib3NfdmVyc2lvbiI6IjEwIiwicmVmZXJyZXIiOiIiLCJyZWZlcnJpbmdfZG9tYWluIjoiIiwicmVmZXJyZXJfY3VycmVudCI6IiIsInJlZmVycmluZ19kb21haW5fY3VycmVudCI6IiIsInJlbGVhc2VfY2hhbm5lbCI6InN0YWJsZSIsImNsaWVudF9idWlsZF9udW1iZXIiOjI2NTQyNiwiY2xpZW50X2V2ZW50X3NvdXJjZSI6bnVsbH0=",
        "X-Discord-Locale": "en-US",
        "Origin":  "https://discord.com",
        "Referer": "https://discord.com/channels/@me",
    }

def bot_hdrs(token):
    return {
        "Authorization": "Bot " + token,
        "Content-Type":  "application/json",
        "User-Agent":    "DiscordBot (https://discord.com, 10)",
    }

def safe_req(method, url, headers, payload=None, retries=6):
    for _ in range(retries):
        try:
            if method == "GET":
                r = requests.get(url, headers=headers)
            elif method == "POST":
                r = requests.post(url, headers=headers, json=payload or {})
            elif method == "DELETE":
                r = requests.delete(url, headers=headers)
            elif method == "PATCH":
                r = requests.patch(url, headers=headers, json=payload or {})
            elif method == "PUT":
                r = requests.put(url, headers=headers, json=payload or {})
            else:
                return None

            if r.status_code == 429:
                try:
                    wait = float(r.json().get("retry_after", 3))
                except Exception:
                    wait = 3
                print("  " + D("Rate limited - waiting " + str(round(wait, 1)) + "s..."))
                time.sleep(wait + 0.5)
                continue

            return r
        except Exception as ex:
            print("  " + E("Request error: " + str(ex)))
            time.sleep(2)
    return None

def ureq(method, path, token, payload=None):
    return safe_req(method, API + path, user_hdrs(token), payload)

def breq(method, path, token, payload=None):
    return safe_req(method, API + path, bot_hdrs(token), payload)

def download_image_b64(url):
    try:
        r = requests.get(url, timeout=15)
        if r.status_code == 200:
            mime = r.headers.get("Content-Type", "image/png").split(";")[0].strip()
            b64  = base64.b64encode(r.content).decode("utf-8")
            return "data:" + mime + ";base64," + b64
    except Exception:
        pass
    return None

# ── Channel types ─────────────────────────────────────────────────
CH_TYPES = {0: "TEXT", 2: "VOICE", 4: "CATEGORY", 5: "ANNOUNCEMENT", 13: "STAGE", 15: "FORUM"}
CH_IDS   = {"TEXT": 0, "VOICE": 2, "CATEGORY": 4, "ANNOUNCEMENT": 5, "STAGE": 13, "FORUM": 15}

# ── Scrape ────────────────────────────────────────────────────────
def scrape(user_token, src_id):
    print("  " + D("Fetching server info..."))
    r = ureq("GET", "/guilds/" + str(src_id) + "?with_counts=true", user_token)
    gdata      = r.json() if r and r.status_code == 200 else {}
    guild_name = gdata.get("name", "Unknown")
    print("  " + M("Server      : " + guild_name))

    # Pull all server traits
    description      = gdata.get("description") or ""
    icon_hash        = gdata.get("icon")
    banner_hash      = gdata.get("banner")
    splash_hash      = gdata.get("splash")
    features         = gdata.get("features", [])
    verification     = gdata.get("verification_level", 0)
    explicit_filter  = gdata.get("explicit_content_filter", 0)
    default_notif    = gdata.get("default_message_notifications", 0)
    preferred_locale = gdata.get("preferred_locale", "en-US")
    everyone_id      = str(src_id)

    # Build image URLs
    icon_url   = "https://cdn.discordapp.com/icons/"   + str(src_id) + "/" + icon_hash   + ".png?size=1024" if icon_hash   else None
    banner_url = "https://cdn.discordapp.com/banners/"  + str(src_id) + "/" + banner_hash + ".png?size=1024" if banner_hash else None
    splash_url = "https://cdn.discordapp.com/splashes/" + str(src_id) + "/" + splash_hash + ".png?size=1024" if splash_hash else None

    print("  " + D("  Description : " + (description[:60] + "..." if len(description) > 60 else description or "none")))
    print("  " + D("  Icon        : " + ("yes" if icon_url   else "none")))
    print("  " + D("  Banner      : " + ("yes" if banner_url else "none")))
    print("  " + D("  Splash      : " + ("yes" if splash_url else "none")))
    print("  " + D("  Features    : " + str(len(features))))
    print("")

    print("  " + D("Fetching channels..."))
    r = ureq("GET", "/guilds/" + str(src_id) + "/channels", user_token)
    if not r or r.status_code != 200:
        print("  " + E("Could not fetch channels: " + (str(r.status_code) if r else "no response")))
        sys.exit(1)
    channels = r.json()
    print("  " + M("Channels    : " + str(len(channels)) + " found"))

    print("  " + D("Fetching roles..."))
    r = ureq("GET", "/guilds/" + str(src_id) + "/roles", user_token)
    if not r or r.status_code != 200:
        print("  " + E("Could not fetch roles: " + (str(r.status_code) if r else "no response")))
        sys.exit(1)
    roles = r.json()
    print("  " + M("Roles       : " + str(len(roles)) + " found"))
    print("")

    # Role id -> name map for overwrites
    src_role_map = {role["id"]: role["name"] for role in roles}

    # ── Roles ─────────────────────────────────────────────────────
    role_list = []
    for role in sorted(roles, key=lambda x: x.get("position", 0)):
        if role["name"] == "@everyone":
            role_list.append({
                "name":        "@everyone",
                "color":       0,
                "hoist":       False,
                "mentionable": False,
                "permissions": role.get("permissions", "0"),
                "is_everyone": True,
            })
            continue
        role_list.append({
            "name":        role["name"],
            "color":       role.get("color", 0),
            "hoist":       role.get("hoist", False),
            "mentionable": role.get("mentionable", False),
            "permissions": role.get("permissions", "0"),
            "is_everyone": False,
        })

    # ── Channels ──────────────────────────────────────────────────
    categories = sorted([c for c in channels if c["type"] == 4], key=lambda x: x.get("position", 0))
    other      = sorted([c for c in channels if c["type"] != 4], key=lambda x: x.get("position", 0))
    cat_ids    = {str(c["id"]) for c in categories}

    def extract_overwrites(ch):
        result = []
        for ow in ch.get("permission_overwrites", []):
            if ow["type"] == 0:
                role_id   = ow["id"]
                role_name = "@everyone" if role_id == everyone_id else src_role_map.get(role_id)
                if role_name:
                    result.append({
                        "role_name": role_name,
                        "allow":     ow.get("allow", "0"),
                        "deny":      ow.get("deny", "0"),
                    })
        return result

    cat_list = []
    for cat in categories:
        children = []
        for ch in other:
            if str(ch.get("parent_id", "")) == str(cat["id"]):
                children.append({
                    "name":       ch["name"],
                    "type":       CH_TYPES.get(ch["type"], "TEXT"),
                    "topic":      ch.get("topic") or "",
                    "nsfw":       ch.get("nsfw", False),
                    "bitrate":    ch.get("bitrate"),
                    "user_limit": ch.get("user_limit"),
                    "slowmode":   ch.get("rate_limit_per_user", 0),
                    "overwrites": extract_overwrites(ch),
                })
        cat_list.append({
            "name":       cat["name"],
            "overwrites": extract_overwrites(cat),
            "children":   children,
        })

    uncat = []
    for ch in other:
        if str(ch.get("parent_id", "")) not in cat_ids:
            uncat.append({
                "name":       ch["name"],
                "type":       CH_TYPES.get(ch["type"], "TEXT"),
                "topic":      ch.get("topic") or "",
                "nsfw":       ch.get("nsfw", False),
                "slowmode":   ch.get("rate_limit_per_user", 0),
                "overwrites": extract_overwrites(ch),
            })

    return {
        "meta": {
            "source_server":   guild_name,
            "source_id":       str(src_id),
            "generated_by":    "NOX DC SV CLONNER -by vntrx.exe",
            "generated_at":    str(datetime.datetime.utcnow()),
        },
        "server_info": {
            "name":                guild_name,
            "description":         description,
            "icon_url":            icon_url,
            "banner_url":          banner_url,
            "splash_url":          splash_url,
            "features":            features,
            "verification_level":  verification,
            "explicit_filter":     explicit_filter,
            "default_notif":       default_notif,
            "preferred_locale":    preferred_locale,
        },
        "roles":         role_list,
        "uncategorized": uncat,
        "categories":    cat_list,
    }

# ── Build ─────────────────────────────────────────────────────────
def build(bot_token, target_id, template, copy_opts):
    roles  = template["roles"]
    cats   = template["categories"]
    uncat  = template["uncategorized"]
    info   = template.get("server_info", {})

    print("  " + M("=" * 62))
    print("  " + M("BUILDING INTO SERVER"))
    print("  " + M("=" * 62))
    print("")

    # ── Optional: Apply server traits first ───────────────────────
    patch_payload = {}

    if copy_opts.get("name"):
        patch_payload["name"] = info.get("name", "Copied Server")
        print("  " + D("Copying server name..."))

    if copy_opts.get("description") and info.get("description"):
        patch_payload["description"] = info["description"]
        print("  " + D("Copying description..."))

    if copy_opts.get("icon") and info.get("icon_url"):
        print("  " + D("Downloading server icon..."))
        b64 = download_image_b64(info["icon_url"])
        if b64:
            patch_payload["icon"] = b64
            print("  " + M("Icon downloaded"))
        else:
            print("  " + E("Failed to download icon"))

    if copy_opts.get("banner") and info.get("banner_url"):
        print("  " + D("Downloading server banner..."))
        b64 = download_image_b64(info["banner_url"])
        if b64:
            patch_payload["banner"] = b64
            print("  " + M("Banner downloaded"))
        else:
            print("  " + E("Failed to download banner"))

    if copy_opts.get("splash") and info.get("splash_url"):
        print("  " + D("Downloading invite splash..."))
        b64 = download_image_b64(info["splash_url"])
        if b64:
            patch_payload["splash"] = b64
            print("  " + M("Splash downloaded"))
        else:
            print("  " + E("Failed to download splash"))

    if copy_opts.get("settings"):
        patch_payload["verification_level"]           = info.get("verification_level", 0)
        patch_payload["explicit_content_filter"]      = info.get("explicit_filter", 0)
        patch_payload["default_message_notifications"]= info.get("default_notif", 0)
        patch_payload["preferred_locale"]             = info.get("preferred_locale", "en-US")
        print("  " + D("Copying server settings..."))

    if patch_payload:
        pr = breq("PATCH", "/guilds/" + str(target_id), bot_token, patch_payload)
        if pr and pr.status_code == 200:
            print("  " + M("Server traits applied"))
        else:
            body = pr.json() if pr else {}
            print("  " + E("Failed to apply some traits: " + str(pr.status_code if pr else "?") + "  " + str(body)))
        print("")

    # ── Clear existing channels ───────────────────────────────────
    print("  " + D("Clearing existing channels..."))
    r = breq("GET", "/guilds/" + str(target_id) + "/channels", bot_token)
    if r and r.status_code == 200:
        for ch in r.json():
            breq("DELETE", "/channels/" + ch["id"], bot_token)
            time.sleep(0.3)
    print("  " + M("Cleared"))
    print("")

    # ── Roles ─────────────────────────────────────────────────────
    everyone_role_id    = str(target_id)
    role_name_to_new_id = {"@everyone": everyone_role_id}

    normal_roles   = [r for r in roles if not r.get("is_everyone")]
    everyone_roles = [r for r in roles if r.get("is_everyone")]

    print("  " + D("Applying @everyone permissions..."))
    for role in everyone_roles:
        pr = breq("PATCH", "/guilds/" + str(target_id) + "/roles/" + everyone_role_id, bot_token, {
            "permissions": str(role.get("permissions", "0")),
        })
        if pr and pr.status_code == 200:
            print("  " + M("  ~ @everyone applied"))
        else:
            print("  " + E("  ! Failed @everyone: " + str(pr.status_code if pr else "?")))
        time.sleep(0.4)

    print("  " + D("Creating " + str(len(normal_roles)) + " roles..."))
    for role in normal_roles:
        rr = breq("POST", "/guilds/" + str(target_id) + "/roles", bot_token, {
            "name":        role["name"],
            "color":       role["color"],
            "hoist":       role["hoist"],
            "mentionable": role["mentionable"],
            "permissions": str(role["permissions"]),
        })
        if rr and rr.status_code in (200, 201):
            new_id = rr.json()["id"]
            role_name_to_new_id[role["name"]] = new_id
            print("  " + M("  + " + role["name"]) + D("  perms: " + str(role["permissions"])))
        else:
            print("  " + E("  ! Failed: " + role["name"] + "  (" + str(rr.status_code if rr else "?") + ")"))
        time.sleep(0.4)
    print("")

    def build_overwrites(ow_list):
        result = []
        for ow in ow_list:
            new_id = role_name_to_new_id.get(ow["role_name"])
            if new_id:
                result.append({
                    "id":    new_id,
                    "type":  0,
                    "allow": str(ow.get("allow", "0")),
                    "deny":  str(ow.get("deny", "0")),
                })
        return result

    def make_channel(ch, parent_id=None):
        type_id = CH_IDS.get(ch["type"], 0)
        p = {
            "name":                  ch["name"],
            "type":                  type_id,
            "permission_overwrites": build_overwrites(ch.get("overwrites", [])),
        }
        if parent_id:           p["parent_id"]            = parent_id
        if ch.get("topic"):     p["topic"]                = ch["topic"]
        if ch.get("nsfw"):      p["nsfw"]                 = True
        if ch.get("slowmode"):  p["rate_limit_per_user"]  = ch["slowmode"]
        if type_id == 2:
            if ch.get("bitrate"):    p["bitrate"]    = ch["bitrate"]
            if ch.get("user_limit"): p["user_limit"] = ch["user_limit"]
        return p

    # ── Uncategorized channels ────────────────────────────────────
    if uncat:
        print("  " + D("Creating uncategorized channels..."))
        for ch in uncat:
            rc = breq("POST", "/guilds/" + str(target_id) + "/channels", bot_token, make_channel(ch))
            if rc and rc.status_code in (200, 201):
                print("  " + M("  # " + ch["name"]))
            else:
                print("  " + E("  ! Failed: " + ch["name"] + "  (" + str(rc.status_code if rc else "?") + ")"))
            time.sleep(0.4)
        print("")

    # ── Categories + children ─────────────────────────────────────
    print("  " + D("Creating categories and channels..."))
    for cat in cats:
        cat_payload = {
            "name":                  cat["name"],
            "type":                  4,
            "permission_overwrites": build_overwrites(cat.get("overwrites", [])),
        }
        rc = breq("POST", "/guilds/" + str(target_id) + "/channels", bot_token, cat_payload)
        if not rc or rc.status_code not in (200, 201):
            print("  " + E("  ! Failed category: " + cat["name"] + "  (" + str(rc.status_code if rc else "?") + ")"))
            continue

        cat_id = rc.json()["id"]
        print("  " + M("  [" + cat["name"] + "]"))
        time.sleep(0.4)

        for ch in cat["children"]:
            rc2    = breq("POST", "/guilds/" + str(target_id) + "/channels", bot_token, make_channel(ch, cat_id))
            prefix = "  v" if ch["type"] in ("VOICE", "STAGE") else "  #"
            if rc2 and rc2.status_code in (200, 201):
                print("  " + M(prefix + " " + ch["name"]))
            else:
                print("  " + E("  ! Failed: " + ch["name"] + "  (" + str(rc2.status_code if rc2 else "?") + ")"))
            time.sleep(0.4)

    print("")
    print("  " + M("=" * 62))
    print("  " + M("COMPLETE"))
    print("  " + D("All roles, permissions and channels built."))
    print("  " + M("=" * 62))

# ── Main ──────────────────────────────────────────────────────────
def run():
    print("")
    print("  " + M("╔" + "═" * 58 + "╗"))
    print("  " + M("║") + "  " + M("JOIN OUR DISCORD COMMUNITY") + " " * 25 + M("║"))
    print("  " + M("╚" + "═" * 58 + "╝"))
    print("  " + D("Join the server: https://discord.gg/zcjQrJYqux"))
    gate = input("  " + M("Type d and press Enter to continue: ")).strip().lower()
    if gate != "d":
        print("  " + E("Access not continued. Exiting."))
        sys.exit(0)
    banner()
    print("  " + E("WARNING: Self-bots violate Discord TOS. Use at your own risk."))
    print("  " + D("-" * 62))
    print("")

    # Step 1: User token
    print("  " + M("STEP 1") + D("  Selfbot (user) token"))
    user_token = input("  " + M("User token : ")).strip()
    if not user_token:
        print("  " + E("No token entered. Exiting.")); sys.exit(1)

    print("")
    print("  " + D("Validating..."))
    r = ureq("GET", "/users/@me", user_token)
    if not r or r.status_code != 200:
        print("  " + E("Invalid user token.")); sys.exit(1)
    u = r.json()
    print("  " + M("Logged in : " + u["username"] + "#" + u.get("discriminator", "0") + "  (" + u["id"] + ")"))
    print("")

    # Step 2: Source server ID
    print("  " + M("STEP 2") + D("  Source server ID (the server to copy)"))
    src_raw = input("  " + M("Source server ID : ")).strip()
    try:
        src_id = int(src_raw)
    except ValueError:
        print("  " + E("Invalid ID. Exiting.")); sys.exit(1)

    print("")
    print("  " + D("Checking membership..."))
    gr = ureq("GET", "/users/@me/guilds", user_token)
    in_server = False
    if gr and gr.status_code == 200:
        for g in gr.json():
            if int(g["id"]) == src_id:
                in_server = True
                break
    if not in_server:
        print("  " + E("You are not in server ID: " + str(src_id)))
        print("  " + D("Join that server first."))
        sys.exit(1)
    print("  " + M("Membership confirmed"))
    print("")

    # Step 3: Scrape
    print("  " + M("STEP 3") + D("  Scraping server..."))
    print("")
    template = scrape(user_token, src_id)

    src_name = template["meta"]["source_server"]
    safe     = "".join(c for c in src_name if c.isalnum() or c in (" ", "-", "_")).strip()
    fname    = safe + "_template.json"
    fpath    = os.path.join(os.path.dirname(os.path.abspath(__file__)), fname)
    with open(fpath, "w", encoding="utf-8") as f:
        json.dump(template, f, indent=2, ensure_ascii=False)
    print("  " + M("JSON saved : " + fname))
    print("")

    # Step 4: Target server ID
    print("  " + M("STEP 4") + D("  Target server ID (the new empty server you created)"))
    tgt_raw = input("  " + M("Target server ID : ")).strip()
    try:
        target_id = int(tgt_raw)
    except ValueError:
        print("  " + E("Invalid ID. Exiting.")); sys.exit(1)
    print("")

    # Step 5: Bot token
    print("  " + M("STEP 5") + D("  Bot token (must be in target server with Admin)"))
    print("  " + D("  discord.com/developers -> Your App -> Bot -> Reset Token"))
    bot_token = input("  " + M("Bot token : ")).strip()
    if not bot_token:
        print("  " + E("No bot token. Exiting.")); sys.exit(1)

    print("")
    print("  " + D("Validating bot..."))
    br = breq("GET", "/users/@me", bot_token)
    if not br or br.status_code != 200:
        print("  " + E("Invalid bot token.")); sys.exit(1)
    bu = br.json()
    print("  " + M("Bot : " + bu.get("username", "Unknown") + "  (" + bu.get("id", "") + ")"))

    print("  " + D("Checking bot is in target server..."))
    sgr = breq("GET", "/guilds/" + str(target_id), bot_token)
    if not sgr or sgr.status_code != 200:
        print("  " + E("Bot is NOT in server ID: " + str(target_id)))
        print("  " + D("Invite: https://discord.com/api/oauth2/authorize?client_id=" + bu.get("id", "") + "&permissions=8&scope=bot"))
        sys.exit(1)
    print("  " + M("Bot confirmed in : " + sgr.json().get("name", str(target_id))))
    print("")

    # ── Optional copy choices ─────────────────────────────────────
    info = template.get("server_info", {})
    print("  " + M("=" * 62))
    print("  " + M("OPTIONAL - What else would you like to copy?"))
    print("  " + M("=" * 62))
    print("")

    copy_opts = {}

    print("  " + D("Server name     : " + info.get("name", "Unknown")))
    copy_opts["name"] = yesno("Copy server name?")

    print("")
    desc = info.get("description") or ""
    print("  " + D("Description     : " + (desc[:60] + "..." if len(desc) > 60 else desc or "none")))
    if desc:
        copy_opts["description"] = yesno("Copy description?")
    else:
        print("  " + D("  (no description to copy)"))
        copy_opts["description"] = False

    print("")
    print("  " + D("Server icon     : " + ("available" if info.get("icon_url")   else "none")))
    copy_opts["icon"] = yesno("Copy server icon?")   if info.get("icon_url")   else False

    print("")
    print("  " + D("Server banner   : " + ("available" if info.get("banner_url") else "none")))
    copy_opts["banner"] = yesno("Copy server banner?") if info.get("banner_url") else False

    print("")
    print("  " + D("Invite splash   : " + ("available" if info.get("splash_url") else "none")))
    copy_opts["splash"] = yesno("Copy invite splash?") if info.get("splash_url") else False

    print("")
    print("  " + D("Server settings : verification level, content filter,"))
    print("  " + D("                  notification defaults, locale"))
    copy_opts["settings"] = yesno("Copy server settings?")

    # ── Summary ───────────────────────────────────────────────────
    print("")
    total_ch = sum(len(c["children"]) for c in template["categories"]) + len(template["uncategorized"])
    total_ow = sum(
        len(c.get("overwrites", [])) + sum(len(ch.get("overwrites", [])) for ch in c["children"])
        for c in template["categories"]
    )
    print("  " + D("-" * 62))
    print("  " + D("  Source     : " + src_name + "  (" + str(src_id) + ")"))
    print("  " + D("  Target     : " + sgr.json().get("name", "") + "  (" + str(target_id) + ")"))
    print("  " + D("  Roles      : " + str(len([r for r in template["roles"] if not r.get("is_everyone")]))))
    print("  " + D("  Channels   : " + str(total_ch)))
    print("  " + D("  Overwrites : " + str(total_ow)))
    extras = [k for k, v in copy_opts.items() if v]
    print("  " + D("  Extras     : " + (", ".join(extras) if extras else "none")))
    print("  " + D("-" * 62))
    print("")

    confirm = input("  " + M("Start building? (y/n): ")).strip().lower()
    if confirm != "y":
        print("  " + D("Cancelled.")); sys.exit(0)

    print("")
    build(bot_token, target_id, template, copy_opts)

    print("")
    print("  " + D("Done. Press Enter to exit."))
    input()

if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        print("")
        print("  " + D("Cancelled."))
        sys.exit(0)