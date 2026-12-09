from src.ingestion.web_loader import load_website

try:
    document = load_website(
        "https://pythontutor.com/"
    )

    print("Website loaded successfully")
    print("Title:", document.metadata["title"])
    print("Characters:", len(document.page_content))
    print(document.page_content[:500])

except Exception as error:
    print("Website loading failed:")
    print(type(error).__name__)
    print(error)