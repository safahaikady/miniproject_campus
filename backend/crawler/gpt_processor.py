
from pathlib import Path
import re
from collections import Counter

# Folder containing the crawled pages
PAGES_DIR = Path(__file__).parent / "pages"

# Read only individual crawled pages
files = [
    file for file in PAGES_DIR.glob("*.md")
    if file.name not in {
        "all_college_data.md",
        "cleaned_college_data.md",
        "final_college_data.md"
    }
]

documents = {}

# First: basic cleaning of each page
for file in files:
    text = file.read_text(encoding="utf-8")

    # Remove images
    text = re.sub(r'!\[.*?\]\(.*?\)', '', text)

    # Keep link text, remove URLs
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)

    # Remove excessive blank lines
    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line]

    documents[file.stem] = lines

# Find lines repeated across multiple pages
line_page_count = Counter()

for lines in documents.values():
    unique_lines = set(lines)
    for line in unique_lines:
        normalized = re.sub(r'\s+', ' ', line).strip().lower()
        if normalized:
            line_page_count[normalized] += 1

# Remove short repeated lines likely to be menus or footer content
final_pages = {}

for page_name, lines in documents.items():
    kept_lines = []
    seen = set()

    for line in lines:
        normalized = re.sub(r'\s+', ' ', line).strip().lower()

        # Remove repeated short navigation/footer lines
        if len(normalized) < 120 and line_page_count[normalized] >= 4:
            continue

        # Remove duplicate lines within the same page
        if normalized in seen:
            continue

        seen.add(normalized)
        kept_lines.append(line)

    final_pages[page_name] = kept_lines

# Save the final combined document
output = []

for page_name, lines in final_pages.items():
    output.append(f"\n\n# {page_name.replace('_', ' ').title()}\n")
    output.extend(lines)

output_file = PAGES_DIR / "final_college_data.md"
output_file.write_text("\n".join(output), encoding="utf-8")

print("Cleaning completed!")
print(f"Pages processed: {len(final_pages)}")
print(f"Final file saved at: {output_file}")
