import requests

def get_citing_papers(openalex_id, per_page=100):
    url = "https://api.openalex.org/works"

    all_papers = []
    page = 1

    while True:
        params = {
            "filter": f"cites:{openalex_id}",
            "per-page": per_page,
            "page": page
        }

        response = requests.get(url, params=params)

        if response.status_code != 200:
            print("Error:", response.status_code)
            print(response.text)
            break

        data = response.json()

        papers = data["results"]

        if not papers:
            break

        all_papers.extend(papers)

        print(f"Downloaded page {page}: {len(papers)} papers")

        page += 1

    return all_papers

doi = "10.1038/nature12373"

url = f"https://api.openalex.org/works/https://doi.org/{doi}"

response = requests.get(url)

print(response.status_code)

if response.status_code != 200:
    print("Something went wrong")
    print(response.text)

else:
    data = response.json()

    print("Title:", data["title"])
    print("Year:", data["publication_year"])
    print("DOI:", data["doi"])
    print("Citations:", data["cited_by_count"])
    print("OpenAlex ID:", data["id"])

    openalex_id = data["id"]

    citing_papers = get_citing_papers(openalex_id)

    import pprint

    pprint.pp(citing_papers[0])

    print("Papers returned:", len(citing_papers))

    #for paper in citing_papers:
        #print(
            #paper["publication_year"],
            #"-",
            #paper["title"]
        #)