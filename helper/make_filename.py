import os
import re
import sys
import unicodedata


def clean_title(title_raw: str) -> str:
    """Clean raw OCR book title into a safe <=100-char filename stem."""
    s = unicodedata.normalize("NFC", title_raw)
    s = re.sub(r"^[ \t]*@@?[tp]?(?=\s|$)", "", s, flags=re.MULTILINE)
    s = re.sub(r"[{}\*\/_]", "", s)

    # Replace newlines/tabs/extra spaces with single space
    s = " ".join(s.split())

    # If all uppercase (and contains letters), convert to title case
    if s.isupper():
        s = s.title()

    # Remove forbidden filename characters \ / : * ? " < > |
    s = re.sub(r'[\\/:*?"<>|]', "", s)

    # Collapse whitespace, limit to 100 chars, then strip trailing dots/spaces
    s = " ".join(s.split())
    s = s[:100].strip().rstrip(".").strip()
    return s

def main():
    if len(sys.argv) < 2:
        print("Usage: python helper/make_filename.py <book_title>")
        sys.exit(1)
        
    raw_title = " ".join(sys.argv[1:])
    cleaned = clean_title(raw_title)
    
    if not cleaned:
        print("Error: Cleaned title is empty.")
        sys.exit(1)
        
    filename = f"{cleaned}.txt"
    os.makedirs("output/work", exist_ok=True)
    with open("output/work/filename.txt", "w", encoding="utf-8") as f:
        f.write(filename + "\n")
        
    print(f"Generated filename: {filename}")
    sys.exit(0)

if __name__ == "__main__":
    main()
