#!/usr/bin/env python3
import argparse
import csv
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) " #агенты браузера не менять их
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
}
def make_session(proxy):
    s = requests.Session()
    s.headers.update(HEADERS)
    if proxy:
        s.proxies = {"http": proxy, "https": proxy}
    return s

def check_tg(session, user, timeout):
    try:
        r = session.get(f"https://t.me/{user}", timeout=timeout)
        if r.status_code != 200:
            return f"http_{r.status_code}"
        if f'content="Telegram: Contact @{user}"' in r.text:
            return "free"
        return "taken"
    except requests.RequestException:
        return "error"
def check_fragment(session, user, timeout):
    try:
        r = session.get(f"https://fragment.com/username/{user}", timeout=timeout)
        if r.status_code == 404:
            return "not_found"
        if r.status_code != 200:
            return f"http_{r.status_code}"

        page = r.text.lower()
        soup = BeautifulSoup(r.text, "html.parser")
        badge = soup.find(class_=lambda x: x and x.startswith("tm-status-"))
        badge_text = badge.get_text(" ", strip=True).lower() if badge else ""
        badge_cls = " ".join(badge.get("class", [])).lower() if badge else ""

        if "auction" in badge_cls or "on auction" in page:
            return "auction"
        if "sale" in badge_cls or "for sale" in page:
            return "sale"
        if "sold" in badge_cls or "sold" in page:
            return "sold"
        if "taken" in badge_cls or "already taken" in page:
            return "taken"
        if "unavail" in badge_cls or "unavailable" in badge_text:
            return "unavailable"
        return "unknown"
    except requests.RequestException:
        return "error"

def worker(chunk, args, lock, counter, rows):
    session = make_session(args.proxy)

    for user in chunk:
        if args.delay > 0:
            time.sleep(random.uniform(args.delay * 0.5, args.delay))

        tg = check_tg(session, user, args.timeout)
        frag = check_fragment(session, user, args.timeout)

        with lock:
            counter[0] += 1
            idx = counter[0]
            print(f"[{idx:>4}/{args.total}] @{user:<15} TG: {tg:<12} FRAG: {frag}", flush=True)
            rows.append((user, tg, frag))

def main():
    p = argparse.ArgumentParser()
    p.add_argument("-f", "--file", default="usernames.txt")
    p.add_argument("-w", "--workers", type=int, default=3)
    p.add_argument("-p", "--proxy", default=None, help="socks5://127.0.0.1:10808")
    p.add_argument("-t", "--timeout", type=float, default=15.0)
    p.add_argument("-d", "--delay", type=float, default=2.0, help="макс. пауза между запросами")
    p.add_argument("-o", "--out", default="results.csv")
    args = p.parse_args()

    try:
        with open(args.file, encoding="utf-8-sig") as f:
            names = [line.strip().lstrip("@") for line in f if line.strip()]
    except FileNotFoundError:
        raise SystemExit(f"Нет файла {args.file}")

    if not names:
        raise SystemExit("Список имён пуст")

    args.total = len(names)
    size = (len(names) + args.workers - 1) // args.workers
    chunks = [names[i:i + size] for i in range(0, len(names), size)]
    lock = threading.Lock()
    counter = [0]
    rows = []
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(worker, chunk, args, lock, counter, rows) for chunk in chunks]
        for fut in futures:
            fut.result()

    rows.sort(key=lambda r: names.index(r[0]))
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["username", "telegram", "fragment"])
        w.writerows(rows)
    #Свободно: тг пускает, а на фрагмент нет продажи,аукциона,продано
    free = [
        u for u, tg, frag in rows
        if tg == "free" and frag not in ("sale", "auction", "sold", "taken")
    ]
    with open("free.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(free))

    print(f"\nГотово за {time.time() - t0:.1f}с | свободных: {len(free)}")
    print(f"CSV: {args.out} | Свободные: free.txt")


if __name__ == "__main__":
    main()
