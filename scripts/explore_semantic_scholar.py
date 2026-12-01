import requests

doi = "10.1038/nature12373"

# Step 1: Find the paper
paper_url = f"https://api.semanticscholar.org/graph/v1/paper/DOI:{doi}"

paper_params = {
    "fields": "paperId,title,year,abstract,citationCount"
}

response = requests.get(paper_url, params=paper_params)

print("Paper status:", response.status_code)

if response.status_code != 200:
    print(response.text)
    exit()

paper = response.json()

paper_id = paper["paperId"]

print("Paper ID:", paper_id)
print("Title:", paper["title"])


# Step 2: Find papers that cite it
citation_url = (
    f"https://api.semanticscholar.org/graph/v1/paper/"
    f"{paper_id}/citations"
)

citation_params = {
    "fields": "title,year,contexts,intents,isInfluential",
    "limit": 10

}

response = requests.get(citation_url, params=citation_params)

print("Citation status:", response.status_code)

if response.status_code == 429:
    print("Semantic Scholar rate limit reached.")
    print("We will continue development using saved/test data.")
    exit()

if response.status_code != 200:
    print("Something went wrong.")
    print(response.text)
    exit()

citation_data = response.json()

print("Citations returned:", len(citation_data["data"]))


# Step 3: Inspect the results
for citation in citation_data["data"]:

    citing_paper = citation["citingPaper"]

    contexts = citation.get("contexts", [])

    for context in contexts:

        occurrence = {
            "citing_paper_id": citing_paper.get("paperId"),
            "citing_paper_title": citing_paper.get("title"),
            "citing_paper_year": citing_paper.get("year"),
            "context": context,
            "semantic_scholar_intents": citation.get("intents", []),
            "is_influential": citation.get("isInfluential")
        }

        print("\n----------------------------")
        print(occurrence)