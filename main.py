import asyncio
from oatd_crawler import OATDCrawler

async def main():
    crawler = OATDCrawler()
    await crawler.crawl()

if __name__ == "__main__":
    asyncio.run(main())