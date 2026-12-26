from src.stock_footage import search

if __name__ == "__main__":
    results=search("volcanic eruption lava")
    print("Filmati compatibili:", len(results))
    for item in results[:3]:
        print(item["title"], item["license"])
    if not results:
        raise RuntimeError("Nessun filmato compatibile trovato nell'archivio")
