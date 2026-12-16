
import asyncio
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse, urldefrag

from crawl4ai import AsyncWebCrawler

BASE_URL = "https://smvitm.sode-edu.in"

PAGES = {
    "about_smvitm": f"{BASE_URL}/about-us/about-smvitm/",
    "vision_mission": f"{BASE_URL}/about-smvitm/vision-mission/",
    "admissions": f"{BASE_URL}/admission/engineering/",
    "cse_department": f"{BASE_URL}/departments/computer-science-engineering/",
    "ece_department": f"{BASE_URL}/departments/electronics-communication/",
    "ai_data_science": f"{BASE_URL}/departments/artificial-intelligence-and-data-science/",
    "ai_machine_learning": f"{BASE_URL}/departments/artificial-intelligence-and-machine-learning/",
    "mba_department": f"{BASE_URL}/departments/master-of-business-administration-mba/",
    "facilities": f"{BASE_URL}/homepage-about/facilities/",
    "placements": f"{BASE_URL}/b-e-placement-cell/",
}

DEPARTMENT_PAGES = {
    "cse_department",
    "ece_department",
    "ai_data_science",
    "ai_machine_learning",
    "mba_department",
}

OUTPUT_DIR = Path(__file__).resolve().parent / "pages"


def get_markdown(result):
    markdown = result.markdown

    if hasattr(markdown, "raw_markdown"):
        return markdown.raw_markdown or ""

    return str(markdown or "")


def find_faculty_links(result):
    """Find individual faculty profile links from a department page."""

    found = set()
    links_data = result.links or {}

    if isinstance(links_data, dict):
        links = links_data.get("internal", [])
    elif isinstance(links_data, list):
        links = links_data
    else:
        links = []

    for link in links:
        if not isinstance(link, dict):
            continue

        href = link.get("href", "")
        link_text = link.get("text", "")

        if not href:
            continue

        full_url = urljoin(BASE_URL, href)
        full_url, _ = urldefrag(full_url)

        parsed = urlparse(full_url)

        if parsed.netloc and parsed.netloc != urlparse(BASE_URL).netloc:
            continue

        searchable = (link_text + " " + full_url).lower()

        is_profile_link = (
            "know more" in searchable
            or "faculty" in searchable
            or "staff" in searchable
            or "profile" in searchable
        )

        if is_profile_link and full_url.startswith(BASE_URL):
            found.add(full_url)

    return sorted(found)


async def crawl_page(crawler, name, url):
    print(f"\nCrawling: {name}")
    print("URL:", url)

    try:
        result = await crawler.arun(url=url)

        if not result.success:
            print("Failed:", result.error_message)
            return None

        content = get_markdown(result)

        if not content.strip():
            print("No content extracted.")
            return None

        output_file = OUTPUT_DIR / f"{name}.md"
        output_file.write_text(content, encoding="utf-8")

        print("Saved:", output_file.name)
        print("Characters:", len(content))

        return result, content

    except Exception as error:
        print("Error:", error)
        return None


async def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Starting SMVITM crawler...")

    successful = 0
    failed = 0
    all_content = []
    visited_urls = set()

    async with AsyncWebCrawler(verbose=True) as crawler:

        for page_name, url in PAGES.items():

            page_result = await crawl_page(crawler, page_name, url)

            if not page_result:
                failed += 1
                continue

            result, content = page_result
            successful += 1
            visited_urls.add(url)

            all_content.append(
                f"\n\n# {page_name.replace('_', ' ').title()}\n"
                f"Source: {url}\n\n{content}"
            )

            # Find individual faculty profiles only on department pages.
            if page_name in DEPARTMENT_PAGES:

                profile_links = find_faculty_links(result)

                print(
                    f"Faculty/profile links found: {len(profile_links)}"
                )

                for index, profile_url in enumerate(profile_links, start=1):

                    if profile_url in visited_urls:
                        continue

                    visited_urls.add(profile_url)

                    profile_name = (
                        f"{page_name}_faculty_{index}"
                    )

                    profile_result = await crawl_page(
                        crawler,
                        profile_name,
                        profile_url
                    )

                    if not profile_result:
                        failed += 1
                        continue

                    _, profile_content = profile_result
                    successful += 1

                    all_content.append(
                        f"\n\n# {page_name.replace('_', ' ').title()} "
                        f"Faculty Profile {index}\n"
                        f"Source: {profile_url}\n\n"
                        f"{profile_content}"
                    )

                    await asyncio.sleep(1)

            await asyncio.sleep(1)

    combined_file = OUTPUT_DIR / "all_college_data.md"

    combined_file.write_text(
        "\n".join(all_content),
        encoding="utf-8"
    )

    print("\n========== CRAWLING SUMMARY ==========")
    print("Successful pages:", successful)
    print("Failed pages:", failed)
    print("Total URLs visited:", len(visited_urls))
    print("Combined file:", combined_file)


if __name__ == "__main__":
    asyncio.run(main())
