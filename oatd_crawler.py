import os
import json
import time
import logging
import asyncio
import aiohttp
from bs4 import BeautifulSoup
from dataclasses import dataclass, asdict
from typing import List, Optional, Dict, Any
from urllib.parse import urljoin
import yaml
import random
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("logs/crawler.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("OATD_Crawler")

os.makedirs("logs", exist_ok=True)
os.makedirs("output", exist_ok=True)
os.makedirs("config", exist_ok=True)

@dataclass
class Thesis:
    title: str
    author: str
    institution: str
    year: int
    abstract: str
    detail_url: str
    pdf_url: str
    crawl_time: str = datetime.now().isoformat()

class OATDCrawler:
    def __init__(self, config_path="config/config.yaml"):
        self.config = self._load_config(config_path)
        self.session = None
        self.results = []
        self.failed_urls = []
        self.processed_urls = set()

    def _load_config(self, config_path):
        default = {
            "base_url": "https://oatd.org",
            "search_url": "https://oatd.org/search?q=*",
            "target_count": 5000,
            "concurrency": 10,
            "max_retries": 3,
            "timeout": 30,
            "delay_range": [1, 3],
            "output_path": "output/theses.jsonl",
            "proxy": None,
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                user_config = yaml.safe_load(f)
                if user_config:
                    default.update(user_config)
        return default

    async def _init_session(self):
        if not self.session:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=self.config["timeout"]),
                headers={"User-Agent": self.config["user_agent"]},
                connector=aiohttp.TCPConnector(ssl=False)
            )

    async def _fetch(self, url, retry=0):
        try:
            await self._init_session()
            await asyncio.sleep(random.uniform(*self.config["delay_range"]))
            async with self.session.get(url, proxy=self.config["proxy"]) as response:
                if response.status == 200:
                    return await response.text()
                if retry < self.config["max_retries"]:
                    await asyncio.sleep(2 ** retry)
                    return await self._fetch(url, retry + 1)
        except Exception as e:
            logger.warning(f"Fetch failed {url}: {str(e)}")
        return None

    def _parse_detail(self, html, url):
        try:
            soup = BeautifulSoup(html, "html.parser")
            thesis = Thesis(
                title=soup.find("h1").get_text(strip=True) if soup.find("h1") else "",
                author=soup.find(class_="author").get_text(strip=True) if soup.find(class_="author") else "",
                institution=soup.find(class_="institution").get_text(strip=True) if soup.find(class_="institution") else "",
                year=int(soup.find(class_="year").get_text(strip=True)) if soup.find(class_="year") and soup.find(class_="year").get_text(strip=True).isdigit() else 0,
                abstract=soup.find(class_="abstract").get_text(strip=True) if soup.find(class_="abstract") else "",
                detail_url=url,
                pdf_url=urljoin(url, soup.find("a", href=True)["href"]) if soup.find("a", href=True) else ""
            )
            return thesis if thesis.title and thesis.author and thesis.pdf_url else None
        except Exception as e:
            logger.warning(f"Parse failed {url}: {str(e)}")
            return None

    async def crawl(self):
        logger.info("Start crawling OATD theses...")
        page = 1
        while len(self.results) < self.config["target_count"]:
            logger.info(f"Crawling page {page}, collected: {len(self.results)}")
            list_url = f"{self.config['search_url']}&page={page}"
            list_html = await self._fetch(list_url)
            if not list_html:
                page += 1
                continue
            soup = BeautifulSoup(list_html, "html.parser")
            tasks = []
            for a_tag in soup.find_all("a", href=True):
                detail_url = urljoin(self.config["base_url"], a_tag["href"])
                if "thesis" in detail_url and detail_url not in self.processed_urls:
                    tasks.append(self._crawl_single(detail_url))
            await asyncio.gather(*tasks)
            self._save()
            page += 1
        self._save()
        logger.info(f"Done! Total: {len(self.results)}")
        if self.session:
            await self.session.close()

    async def _crawl_single(self, url):
        self.processed_urls.add(url)
        html = await self._fetch(url)
        if html:
            thesis = self._parse_detail(html, url)
            if thesis:
                self.results.append(thesis)

    def _save(self):
        with open(self.config["output_path"], "w", encoding="utf-8") as f:
            for thesis in self.results:
                f.write(json.dumps(asdict(thesis), ensure_ascii=False) + "\n")