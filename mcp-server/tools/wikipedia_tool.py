import wikipediaapi
from typing import Dict, Any

class WikipediaTool:
    def __init__(self):
        self.wiki = wikipediaapi.Wikipedia('ReActAgent/1.0', 'en')
        self.description = "Search and retrieve information from Wikipedia"
        self.parameters_schema = {
            "query": {"type": "string", "description": "Search query or page title", "required": True},
            "sentences": {"type": "integer", "description": "Number of sentences to return", "default": 3}
        }

    async def execute(self, query: str, sentences: int = 3, **kwargs) -> Dict[str, Any]:
        try:
            page = self.wiki.page(query)

            if not page.exists():
                # Try searching
                search_results = self.wiki.search(query, results=5)
                if search_results:
                    page = self.wiki.page(search_results[0])
                else:
                    return {"error": f"No Wikipedia page found for '{query}'"}

            # Get summary
            summary = page.summary[:500] if page.summary else "No content available"

            return {
                "title": page.title,
                "summary": summary,
                "url": page.fullurl if hasattr(page, 'fullurl') else None
            }
        except Exception as e:
            return {"error": f"Wikipedia search error: {str(e)}"}
