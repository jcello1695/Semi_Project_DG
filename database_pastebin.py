import requests
from bs4 import BeautifulSoup
import sqlite3
import time
import random

DB_NAME = ("dg_pastebin.db")
TARGET_URL = "https://pastebin.com/archive"
BASE_URL = "https://pastebin.com"
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
}

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pastes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            url TEXT UNIQUE,
            content TEXT,
            crawled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    return conn

def get_recent_links():
    try:
        print(f"[*] {TARGET_URL} 접속 중...")
        response = requests.get(TARGET_URL, headers=HEADERS)

        if response.status_code != 200:
            print(f"[!] 접속 실패: Status Code {response.status_code}")
            return []

        soup = BeautifulSoup(response.text, 'html.parser')

        links = []
        for a_tag in soup.select('table.maintable tr td:first-child a'):
            href = a_tag.get('href')
            if href:
                links.append(href)

        return links
    except Exception as e:
        print(f"[!] 목록 가져오기 에러: {e}")
        return []


def get_paste_content(link_slug):
    raw_url = f"{BASE_URL}/raw{link_slug}"
    try:
        response = requests.get(raw_url, headers=HEADERS)
        if response.status_code == 200:
            return response.text
        return None
    except Exception as e:
        print(f"[!] 콘텐츠 다운로드 에러 ({link_slug}): {e}")
        return None

def run_crawler():
    conn = init_db()
    cursor = conn.cursor()

    print("--- 크롤링 시작 ---")

    links = get_recent_links()
    print(f"[*] 발견한 링크 수 : {len(links)}")

    for link in links:
        cursor.execute("SELECT id FROM pastes WHERE url = ?", (link,))
        if cursor.fetchone():
            print(f"[Pass] 이미 수집됨 : {link}")
            continue

        print(f"[Get] 수집 중 : {link}")
        content = get_paste_content(link)

        if content:
            try:
                cursor.execute("INSERT INTO pastes (title, url, content) VALUES (?, ?, ?)",
                               (f"Paste {link}", link, content))
                conn.commit()
                print(f"[Save] 저장 완료 ({len(content)} bytes)")
            except Exception as e:
                print(f"[!] DB 저장 에러: {e}")

        sleep_time = random.uniform(2, 5)
        time.sleep(sleep_time)

    conn.close()
    print("--- 크롤링 종료 ---")


if __name__ == "__main__":
    run_crawler()