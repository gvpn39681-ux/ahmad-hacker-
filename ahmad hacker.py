#!/usr/bin/env python3
"""
أداة استطلاع عامة متعددة المنصات تعمل باسم المستخدم (username) - ابن الأسد.
المنصات: [1] Instagram - [2] Facebook - [3] TikTok - [4] Telegram
تفحص البيانات العامة الظاهرة فقط وتدقق النصوص العلنية بحثاً عن بريد أو رقم منشور علناً.
"""

import json
import os
import re
import sys
from typing import Any, Dict, List
from urllib.parse import urlparse

try:
  from bs4 import BeautifulSoup
  import requests
except ImportError:
  print(
      "[!] يرجى تثبيت المكتبات المطلوبة: pip install requests beautifulsoup4"
  )
  sys.exit(1)

if sys.platform in ["linux", "linux2"]:
  W = "\033[0m"
  G = "\033[32;1m"
  R = "\033[31;1m"
  Y = "\033[33;1m"
  C = "\033[36;1m"
else:
  W = G = R = Y = C = ""

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"(?:\+?\d[\d\s\-().]{7,}\d)")

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9,ar;q=0.8",
}

PLATFORM_ORDER = ["1", "2", "3", "4"]


def normalize_username(raw_input: str) -> str:
  """يستخرج اسم المستخدم النظيف سواء أُدخل كـ username أو @username أو رابط."""
  val = raw_input.strip()
  if not val:
    return ""

  if val.startswith("http://") or val.startswith("https://"):
    parsed = urlparse(val)
    parts = [p for p in parsed.path.split("/") if p]
    if parts:
      val = parts[-1]

  val = val.strip().lstrip("@").split("?")[0].strip("/")
  return val


def banner() -> None:
  print(f"\n{R}  ___  ____ ___ _____   __  __       _ _   _       _   _ {W}")
  print(f"{R} / _ \\/ ___|_ _|  ___| |  \\/  |_   _| | |_(_)     | | | |{W}")
  print(f"{R}| | | \\___ \\| || |_    | |\\/| | | | | | __| |_____| | | |{W}")
  print(f"{R}| |_| |___) | ||  _|   | |  | | |_| | | |_| |_____| |_| |{W}")
  print(
      f"{R} \\___/|____/___|_|     |_|  |_|\\__,_|_|\\__|_|      \\___/ {W}"
  )
  print(f"       {W}[{Y}ابن الأسد{W}] [{G}Username-Based Public OSINT{W}]\n")


def show_platform_menu() -> None:
  print(f"{C}[-------- اختر المنصة --------]{W}")
  print(f"  {G}[ 1 ]{W}  Instagram  (انستا - باليوزر)")
  print(f"  {G}[ 2 ]{W}  Facebook   (فيس بوك - باليوزر)")
  print(f"  {G}[ 3 ]{W}  TikTok     (تيك توك - باليوزر)")
  print(f"  {G}[ 4 ]{W}  Telegram   (تليجرام - باليوزر)")
  print(f"  {Y}[ 0 ]{W}  خروج (Exit)\n")


def show_commands(platform_name: str) -> None:
  print(f"\n  {G}COMMAND      DESCRIPTION ({platform_name} - Username){W}")
  print("  -------      ------------------------------------------")
  print("  get_info     Fetch public profile by username & scan visible text")
  print(
      "  scan_all     Scan one username across IG, FB, TT, and TG at once"
  )
  print("  dump_mail    Save public-text emails by usernames to output/")
  print("  dump_phone   Save public-text phones by usernames to output/")
  print("  switch       Change platform (1-4)")
  print("  clear        Clear terminal")
  print("  help         Show commands")
  print("  exit         Exit program\n")


def extract_contacts(texts: List[str]) -> Dict[str, List[str]]:
  emails = set()
  phones = set()
  for blob in texts:
    if not blob:
      continue
    for match in EMAIL_RE.findall(blob):
      emails.add(match.strip())
    for match in PHONE_RE.findall(blob):
      digits = re.sub(r"\D", "", match)
      if len(digits) >= 8:
        phones.add(re.sub(r"[^\d+]", "", match))
  return {
      "emails": sorted(emails),
      "phones": sorted(phones),
  }


def fetch_tiktok(username: str) -> Dict[str, Any]:
  url = f"https://www.tiktok.com/@{username}"
  resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=15)
  resp.raise_for_status()

  soup = BeautifulSoup(resp.text, "html.parser")
  script = soup.find("script", id="__UNIVERSAL_DATA_FOR_REHYDRATION__")

  user: Dict[str, Any] = {}
  stats: Dict[str, Any] = {}
  if script and script.string:
    payload = json.loads(script.string)
    scope = payload.get("__DEFAULT_SCOPE__", {})
    info = scope.get("webapp.user-detail", {}).get("userInfo", {})
    user = info.get("user", {}) or {}
    stats = info.get("stats", {}) or {}

  nickname = user.get("nickname") or ""
  bio = user.get("signature") or ""
  bio_link_raw = user.get("bioLink")
  bio_link = (
      bio_link_raw.get("link", "") if isinstance(bio_link_raw, dict) else ""
  )
  contacts = extract_contacts([nickname, bio, bio_link])

  return {
      "platform": "TikTok",
      "username": user.get("uniqueId", username),
      "id": user.get("id") or "N/A",
      "title": nickname or "N/A",
      "bio": bio or "N/A",
      "link": bio_link or url,
      "extra": (
          f"Followers: {stats.get('followerCount', 'N/A')} | Videos:"
          f" {stats.get('videoCount', 'N/A')}"
      ),
      "emails": contacts["emails"],
      "phones": contacts["phones"],
  }


def fetch_telegram(username: str) -> Dict[str, Any]:
  url = f"https://t.me/{username}"
  resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=15)
  resp.raise_for_status()

  soup = BeautifulSoup(resp.text, "html.parser")
  title_el = soup.find("div", class_="tgme_page_title")
  desc_el = soup.find("div", class_="tgme_page_description")
  extra_el = soup.find("div", class_="tgme_page_extra")

  title = title_el.get_text(" ", strip=True) if title_el else ""
  desc = desc_el.get_text("\n", strip=True) if desc_el else ""
  extra = extra_el.get_text(" ", strip=True) if extra_el else ""

  contacts = extract_contacts([title, desc, extra])
  return {
      "platform": "Telegram",
      "username": username,
      "id": "N/A",
      "title": title or "N/A",
      "bio": desc or "N/A",
      "link": url,
      "extra": extra or "N/A",
      "emails": contacts["emails"],
      "phones": contacts["phones"],
  }


def fetch_instagram(username: str) -> Dict[str, Any]:
  url = f"https://www.instagram.com/{username}/"
  resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=15)
  resp.raise_for_status()

  soup = BeautifulSoup(resp.text, "html.parser")
  og_title = soup.find("meta", property="og:title")
  og_desc = soup.find("meta", property="og:description")

  title = og_title.get("content", "").strip() if og_title else ""
  desc = og_desc.get("content", "").strip() if og_desc else ""
  contacts = extract_contacts([title, desc])

  return {
      "platform": "Instagram",
      "username": username,
      "id": "N/A",
      "title": title or "N/A",
      "bio": desc or "N/A",
      "link": url,
      "extra": "Public meta tags only",
      "emails": contacts["emails"],
      "phones": contacts["phones"],
  }


def fetch_facebook(username: str) -> Dict[str, Any]:
  url = f"https://www.facebook.com/{username}"
  resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=15)
  resp.raise_for_status()

  soup = BeautifulSoup(resp.text, "html.parser")
  title_el = soup.find("title")
  og_desc = soup.find("meta", property="og:description")

  title = title_el.get_text(" ", strip=True) if title_el else ""
  desc = og_desc.get("content", "").strip() if og_desc else ""
  contacts = extract_contacts([title, desc, resp.url])

  return {
      "platform": "Facebook",
      "username": username,
      "id": "N/A",
      "title": title or "N/A",
      "bio": desc or "N/A",
      "link": resp.url,
      "extra": "Public page metadata only",
      "emails": contacts["emails"],
      "phones": contacts["phones"],
  }


def fetch_by_platform(choice: str, raw_target: str) -> Dict[str, Any]:
  username = normalize_username(raw_target)
  if not username:
    raise ValueError("اسم المستخدم (username) فارغ")
  if choice == "1":
    return fetch_instagram(username)
  if choice == "2":
    return fetch_facebook(username)
  if choice == "3":
    return fetch_tiktok(username)
  if choice == "4":
    return fetch_telegram(username)
  raise ValueError("منصة غير معروفة")


def print_result(data: Dict[str, Any]) -> None:
  mails = ", ".join(data.get("emails") or []) or "none in public text"
  phones = ", ".join(data.get("phones") or []) or "none in public text"
  print(f"\n{G}[-------- {data.get('platform')} PUBLIC DATA --------]{W}")
  print(f"{W}[*] Username  : {G}{data.get('username')}{W}")
  print(f"{W}[*] ID        : {data.get('id')}")
  print(f"{W}[*] Title     : {data.get('title')}")
  print(f"{W}[*] Extra     : {data.get('extra')}")
  print(f"{W}[*] Bio/Desc  : {data.get('bio')}")
  print(f"{W}[*] URL       : {data.get('link')}")
  print(f"{W}[*] Emails    : {Y}{mails}{W}")
  print(f"{W}[*] Phones    : {Y}{phones}{W}\n")


def scan_all_platforms(raw_target: str) -> None:
  username = normalize_username(raw_target)
  if not username:
    print(f"{R}[!] اسم المستخدم (username) فارغ{W}")
    return

  print(f"\n{C}[*] Scanning '{username}' across IG, FB, TT, and TG...{W}")
  for p_code in PLATFORM_ORDER:
    try:
      res = fetch_by_platform(p_code, username)
      print_result(res)
    except Exception as exc:
      print(f"{R}[!] Platform {p_code} failed for '{username}': {exc}{W}")


def batch_dump(
    choice: str, platform_slug: str, field_key: str, suffix: str
) -> None:
  raw = input(
      f"{W}[?] Usernames separated by comma (e.g. user1,user2): {W}"
  ).strip()
  targets = [t.strip() for t in raw.split(",") if t.strip()]
  if not targets:
    print(f"{R}[!] لم يتم إدخال أي يوزر{W}")
    return

  os.makedirs("output", exist_ok=True)
  out_path = os.path.join("output", f"{platform_slug}_{suffix}.txt")
  lines: List[str] = []

  for item in targets:
    try:
      res = fetch_by_platform(choice, item)
      for val in res.get(field_key) or []:
        line = f"{res['username']}: {val}"
        lines.append(line)
        print(f"{W}[{G}{res['username']}{W}] {R}>>{W} {val}")
    except Exception as exc:
      print(f"{R}[!] تعذر فحص {item}: {exc}{W}")

  with open(out_path, "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + ("\n" if lines else ""))
  print(f"{W}[*] تم حفظ {len(lines)} نتيجة في {out_path}\n")


def select_platform() -> str:
  while True:
    show_platform_menu()
    choice = input(f"{R}Select Platform{W} >> ").strip()
    if choice == "0":
      print(f"{R}[!] خروج{W}")
      sys.exit(0)
    if choice in ["1", "2", "3", "4"]:
      return choice
    print(f"{R}[!] اختر رقماً من 1 إلى 4 أو 0 للخروج.{W}")


def main() -> None:
  platforms = {
      "1": ("Instagram", "instagram"),
      "2": ("Facebook", "facebook"),
      "3": ("TikTok", "tiktok"),
      "4": ("Telegram", "telegram"),
  }
  banner()
  choice = select_platform()
  p_name, p_slug = platforms[choice]
  show_commands(p_name)

  while True:
    try:
      cmd = input(f"{R}{p_name}{W} >> ").strip()
    except (KeyboardInterrupt, EOFError):
      print(f"\n{R}[!] خروج{W}")
      sys.exit(0)

    if not cmd:
      continue

    low = cmd.lower()
    if low == "help":
      show_commands(p_name)
    elif low == "switch":
      choice = select_platform()
      p_name, p_slug = platforms[choice]
      show_commands(p_name)
    elif low == "clear":
      os.system("cls" if os.name == "nt" else "clear")
      banner()
      show_commands(p_name)
    elif low == "exit":
      print(f"{R}[!] خروج{W}")
      sys.exit(0)
    elif low == "get_info":
      target = input(f"{W}[?] {p_name} username: {W}").strip()
      try:
        print_result(fetch_by_platform(choice, target))
      except Exception as exc:
        print(f"{R}[!] خطأ: {exc}{W}")
    elif low == "scan_all":
      target = input(f"{W}[?] Username across all platforms: {W}").strip()
      scan_all_platforms(target)
    elif low == "dump_mail":
      batch_dump(choice, p_slug, "emails", "mails")
    elif low == "dump_phone":
      batch_dump(choice, p_slug, "phones", "phones")
    else:
      print(f"{R}[!] الأمر '{cmd}' غير معروف. اكتب 'help'.{W}")


if __name__ == "__main__":
  main()
