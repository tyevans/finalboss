"""Web search tool for performing web searches using the DDGS library."""

import asyncio
import time
from typing import Dict, Any, Optional, List
from ddgs import DDGS
from ddgs.exceptions import DDGSException, RatelimitException, TimeoutException


class WebSearchTool:
    """
    Built-in tool for performing web searches using DDGS (DuckDuckGo Search).
    
    This tool allows agents to search the web with support for:
    - Text search with multiple backends (DuckDuckGo, Google, Bing, etc.)
    - Image search
    - Video search
    - News search
    - Books search
    - Region and language filtering
    - Safe search controls
    - Time-based filtering
    - Multiple search backends with fallback
    """
    
    # Tool metadata
    NAME = "web_search"
    DESCRIPTION = "Search the web using multiple search engines (DuckDuckGo, Google, Bing, etc.) with support for text, images, videos, news, and books"
    VERSION = "1.0.0"
    CATEGORY = "integration"
    
    # Default configuration
    DEFAULT_TIMEOUT = 10  # seconds
    DEFAULT_MAX_RESULTS = 10
    DEFAULT_REGION = "us-en"
    DEFAULT_SAFESEARCH = "moderate"
    DEFAULT_BACKEND = "auto"
    DEFAULT_SEARCH_TYPE = "text"
    CONTEXT_LENGTH_WARNING_THRESHOLD = 50000  # 50k characters - warn when content might be too long for LLM context
    CONTEXT_LENGTH_HARD_LIMIT = 100000  # 100k characters - automatically truncate or summarize beyond this
    
    # Search types
    SEARCH_TYPES = {
        'text': 'Search for web pages and text content',
        'images': 'Search for images',
        'videos': 'Search for videos',
        'news': 'Search for news articles',
        'books': 'Search for books'
    }
    
    # Available backends for each search type
    BACKENDS = {
        'text': ['auto', 'bing', 'brave', 'duckduckgo', 'google', 'mojeek', 'mullvad_brave', 'mullvad_google', 'yandex', 'yahoo', 'wikipedia'],
        'images': ['auto', 'duckduckgo'],
        'videos': ['auto', 'duckduckgo'],
        'news': ['auto', 'duckduckgo', 'yahoo'],
        'books': ['auto', 'annasarchive']
    }
    
    # Safe search options
    SAFESEARCH_OPTIONS = ['on', 'moderate', 'off']
    
    # Time limit options
    TIMELIMIT_OPTIONS = ['d', 'w', 'm', 'y']  # day, week, month, year
    
    # Region codes (common ones)
    COMMON_REGIONS = [
        'us-en', 'uk-en', 'ca-en', 'au-en', 'nz-en',  # English
        'de-de', 'fr-fr', 'es-es', 'it-it', 'pt-pt',  # European
        'ru-ru', 'cn-zh', 'jp-ja', 'kr-ko', 'in-en'   # Other major regions
    ]
    
    def __init__(self, config: Optional[Dict[str, Any]] = None, db_session: Optional[Any] = None):
        """
        Initialize the web search tool with optional configuration.
        
        Args:
            config: Optional configuration dictionary with keys:
                - timeout: Request timeout in seconds (default: 10)
                - max_results: Maximum number of results (default: 10)
                - region: Default region (default: 'us-en')
                - safesearch: Default safe search setting (default: 'moderate')
                - backend: Default backend (default: 'auto')
                - search_type: Default search type (default: 'text')
                - proxy: Proxy configuration (optional)
                - verify_ssl: SSL verification (default: True)
            db_session: Optional database session for accessing inference backends
        """
        self.config = config or {}
        self.db_session = db_session
        self.timeout = self.config.get('timeout', self.DEFAULT_TIMEOUT)
        self.max_results = self.config.get('max_results', self.DEFAULT_MAX_RESULTS)
        self.region = self.config.get('region', self.DEFAULT_REGION)
        self.safesearch = self.config.get('safesearch', self.DEFAULT_SAFESEARCH)
        self.backend = self.config.get('backend', self.DEFAULT_BACKEND)
        self.search_type = self.config.get('search_type', self.DEFAULT_SEARCH_TYPE)
        self.proxy = self.config.get('proxy', None)
        self.verify_ssl = self.config.get('verify_ssl', True)
    
    async def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the web search tool with the given parameters.
        
        Args:
            parameters: Dictionary containing:
                - query (required): The search query
                - search_type (optional): Type of search ('text', 'images', 'videos', 'news', 'books')
                - max_results (optional): Maximum number of results to return
                - region (optional): Region code (e.g., 'us-en', 'uk-en')
                - safesearch (optional): Safe search setting ('on', 'moderate', 'off')
                - timelimit (optional): Time limit for results ('d', 'w', 'm', 'y')
                - backend (optional): Search backend to use
                - page (optional): Page number for results (default: 1)
                - include_snippets (optional): Whether to include content snippets (default: True)
                - additional_params (optional): Additional search parameters specific to search type
        
        Returns:
            Dictionary containing:
                - success: Boolean indicating if the search was successful
                - search_type: The search type used
                - query: The search query
                - results: List of search results
                - total_results: Number of results returned
                - page: Page number
                - region: Region used
                - backend: Backend(s) used
                - execution_time_ms: Execution time in milliseconds
                - context_length_warning: Whether results might be too long for LLM context
                - error: Error message if the search failed
        """
        start_time = time.time()
        
        try:
            # Validate required parameters
            if 'query' not in parameters:
                return self._error_response(
                    "Missing required parameter 'query'",
                    start_time
                )
            
            query = parameters['query']
            if not isinstance(query, str) or not query.strip():
                return self._error_response(
                    "Parameter 'query' must be a non-empty string",
                    start_time
                )
            
            # Get search parameters
            search_type = parameters.get('search_type', self.search_type)
            if search_type not in self.SEARCH_TYPES:
                return self._error_response(
                    f"Invalid search_type '{search_type}'. Must be one of: {list(self.SEARCH_TYPES.keys())}",
                    start_time
                )
            
            max_results = parameters.get('max_results', self.max_results)
            region = parameters.get('region', self.region)
            safesearch = parameters.get('safesearch', self.safesearch)
            timelimit = parameters.get('timelimit', None)
            backend = parameters.get('backend', self.backend)
            page = parameters.get('page', 1)
            include_snippets = parameters.get('include_snippets', True)
            additional_params = parameters.get('additional_params', {})
            
            # Validate parameters
            if safesearch not in self.SAFESEARCH_OPTIONS:
                return self._error_response(
                    f"Invalid safesearch '{safesearch}'. Must be one of: {self.SAFESEARCH_OPTIONS}",
                    start_time
                )
            
            if timelimit and timelimit not in self.TIMELIMIT_OPTIONS:
                return self._error_response(
                    f"Invalid timelimit '{timelimit}'. Must be one of: {self.TIMELIMIT_OPTIONS}",
                    start_time
                )
            
            if backend not in self.BACKENDS[search_type]:
                return self._error_response(
                    f"Invalid backend '{backend}' for search type '{search_type}'. Must be one of: {self.BACKENDS[search_type]}",
                    start_time
                )
            
            # Initialize DDGS client
            ddgs_client = DDGS(
                proxy=self.proxy,
                timeout=self.timeout,
                verify=self.verify_ssl
            )
            
            # Perform search based on type
            results = []
            try:
                if search_type == 'text':
                    results = await self._search_text(
                        ddgs_client, query, region, safesearch, timelimit, 
                        max_results, page, backend, additional_params
                    )
                elif search_type == 'images':
                    results = await self._search_images(
                        ddgs_client, query, region, safesearch, timelimit,
                        max_results, page, backend, additional_params
                    )
                elif search_type == 'videos':
                    results = await self._search_videos(
                        ddgs_client, query, region, safesearch, timelimit,
                        max_results, page, backend, additional_params
                    )
                elif search_type == 'news':
                    results = await self._search_news(
                        ddgs_client, query, region, safesearch, timelimit,
                        max_results, page, backend, additional_params
                    )
                elif search_type == 'books':
                    results = await self._search_books(
                        ddgs_client, query, max_results, page, backend, additional_params
                    )
                
                # Process results for context length
                processed_results = self._process_results(results, include_snippets)
                total_results = len(processed_results)
                
                # Check context length
                results_text = str(processed_results)
                context_length_warning = len(results_text) > self.CONTEXT_LENGTH_WARNING_THRESHOLD
                
                execution_time_ms = int((time.time() - start_time) * 1000)
                
                return {
                    'success': True,
                    'search_type': search_type,
                    'query': query,
                    'results': processed_results,
                    'total_results': total_results,
                    'page': page,
                    'region': region,
                    'backend': backend,
                    'execution_time_ms': execution_time_ms,
                    'context_length_warning': context_length_warning,
                    'error': None
                }
                
            except RatelimitException:
                return self._error_response(
                    "Search rate limit exceeded. Please try again later.",
                    start_time,
                    search_type=search_type
                )
            except TimeoutException:
                return self._error_response(
                    f"Search timed out after {self.timeout} seconds",
                    start_time,
                    search_type=search_type
                )
            except DDGSException as e:
                return self._error_response(
                    f"Search service error: {str(e)}",
                    start_time,
                    search_type=search_type
                )
                
        except Exception as e:
            return self._error_response(
                f"Unexpected error: {str(e)}",
                start_time,
                search_type=parameters.get('search_type', self.search_type)
            )
    
    async def _search_text(
        self, ddgs_client: DDGS, query: str, region: str, safesearch: str,
        timelimit: Optional[str], max_results: int, page: int, backend: str,
        additional_params: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Perform text search."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: list(ddgs_client.text(
                query=query,
                region=region,
                safesearch=safesearch,
                timelimit=timelimit,
                max_results=max_results,
                page=page,
                backend=backend
            ))
        )
    
    async def _search_images(
        self, ddgs_client: DDGS, query: str, region: str, safesearch: str,
        timelimit: Optional[str], max_results: int, page: int, backend: str,
        additional_params: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Perform image search."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: list(ddgs_client.images(
                query=query,
                region=region,
                safesearch=safesearch,
                timelimit=timelimit,
                max_results=max_results,
                page=page,
                backend=backend,
                size=additional_params.get('size'),
                color=additional_params.get('color'),
                type_image=additional_params.get('type_image'),
                layout=additional_params.get('layout'),
                license_image=additional_params.get('license_image')
            ))
        )
    
    async def _search_videos(
        self, ddgs_client: DDGS, query: str, region: str, safesearch: str,
        timelimit: Optional[str], max_results: int, page: int, backend: str,
        additional_params: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Perform video search."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: list(ddgs_client.videos(
                query=query,
                region=region,
                safesearch=safesearch,
                timelimit=timelimit,
                max_results=max_results,
                page=page,
                backend=backend,
                resolution=additional_params.get('resolution'),
                duration=additional_params.get('duration'),
                license_videos=additional_params.get('license_videos')
            ))
        )
    
    async def _search_news(
        self, ddgs_client: DDGS, query: str, region: str, safesearch: str,
        timelimit: Optional[str], max_results: int, page: int, backend: str,
        additional_params: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Perform news search."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: list(ddgs_client.news(
                query=query,
                region=region,
                safesearch=safesearch,
                timelimit=timelimit,
                max_results=max_results,
                page=page,
                backend=backend
            ))
        )
    
    async def _search_books(
        self, ddgs_client: DDGS, query: str, max_results: int, page: int,
        backend: str, additional_params: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Perform book search."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            lambda: list(ddgs_client.books(
                query=query,
                max_results=max_results,
                page=page,
                backend=backend
            ))
        )
    
    def _process_results(self, results: List[Dict[str, Any]], include_snippets: bool) -> List[Dict[str, Any]]:
        """
        Process search results to optimize for LLM consumption.
        
        Args:
            results: Raw search results
            include_snippets: Whether to include content snippets
            
        Returns:
            Processed results optimized for LLM context
        """
        processed = []
        
        for result in results:
            processed_result = {}
            
            # Common fields
            if 'title' in result:
                processed_result['title'] = result['title']
            if 'href' in result:
                processed_result['url'] = result['href']
            elif 'url' in result:
                processed_result['url'] = result['url']
            
            # Text search specific fields
            if 'body' in result and include_snippets:
                processed_result['snippet'] = result['body']
            
            # Image search specific fields
            if 'image' in result:
                processed_result['image_url'] = result['image']
            if 'thumbnail' in result:
                processed_result['thumbnail_url'] = result['thumbnail']
            if 'height' in result:
                processed_result['height'] = result['height']
            if 'width' in result:
                processed_result['width'] = result['width']
            if 'source' in result:
                processed_result['source'] = result['source']
            
            # Video search specific fields
            if 'content' in result:
                processed_result['video_url'] = result['content']
            if 'description' in result and include_snippets:
                processed_result['description'] = result['description']
            if 'duration' in result:
                processed_result['duration'] = result['duration']
            if 'published' in result:
                processed_result['published'] = result['published']
            if 'publisher' in result:
                processed_result['publisher'] = result['publisher']
            
            # News search specific fields
            if 'date' in result:
                processed_result['date'] = result['date']
            if 'source' in result:
                processed_result['news_source'] = result['source']
            
            # Book search specific fields
            if 'authors' in result:
                processed_result['authors'] = result['authors']
            if 'isbn' in result:
                processed_result['isbn'] = result['isbn']
            if 'year' in result:
                processed_result['year'] = result['year']
            if 'pages' in result:
                processed_result['pages'] = result['pages']
            if 'language' in result:
                processed_result['language'] = result['language']
            if 'download_links' in result:
                processed_result['download_links'] = result['download_links']
            
            processed.append(processed_result)
        
        return processed
    
    def _error_response(
        self, 
        error_message: str, 
        start_time: float,
        search_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a standardized error response.
        
        Args:
            error_message: The error message
            start_time: The start time of the request
            search_type: Optional search type that was requested
        
        Returns:
            Dictionary containing error response
        """
        execution_time_ms = int((time.time() - start_time) * 1000)
        
        response = {
            'success': False,
            'search_type': search_type,
            'query': None,
            'results': [],
            'total_results': 0,
            'page': 1,
            'region': None,
            'backend': None,
            'execution_time_ms': execution_time_ms,
            'context_length_warning': False,
            'error': error_message
        }
        
        return response
    
    @classmethod
    def get_input_schema(cls) -> Dict[str, Any]:
        """
        Get the JSON schema for tool input parameters.
        
        Returns:
            JSON schema dictionary
        """
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query"
                },
                "search_type": {
                    "type": "string",
                    "description": "Type of search to perform",
                    "enum": list(cls.SEARCH_TYPES.keys()),
                    "default": cls.DEFAULT_SEARCH_TYPE
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "minimum": 1,
                    "maximum": 100,
                    "default": cls.DEFAULT_MAX_RESULTS
                },
                "region": {
                    "type": "string",
                    "description": "Region code for localized results (e.g., 'us-en', 'uk-en')",
                    "default": cls.DEFAULT_REGION
                },
                "safesearch": {
                    "type": "string",
                    "description": "Safe search setting",
                    "enum": cls.SAFESEARCH_OPTIONS,
                    "default": cls.DEFAULT_SAFESEARCH
                },
                "timelimit": {
                    "type": "string",
                    "description": "Time limit for results (d=day, w=week, m=month, y=year)",
                    "enum": cls.TIMELIMIT_OPTIONS
                },
                "backend": {
                    "type": "string",
                    "description": "Search backend to use (varies by search type)",
                    "default": cls.DEFAULT_BACKEND
                },
                "page": {
                    "type": "integer",
                    "description": "Page number for results",
                    "minimum": 1,
                    "default": 1
                },
                "include_snippets": {
                    "type": "boolean",
                    "description": "Whether to include content snippets in results",
                    "default": True
                },
                "additional_params": {
                    "type": "object",
                    "description": "Additional search parameters specific to search type",
                    "properties": {
                        "size": {
                            "type": "string",
                            "description": "Image size filter (Small, Medium, Large, Wallpaper)"
                        },
                        "color": {
                            "type": "string",
                            "description": "Image color filter"
                        },
                        "type_image": {
                            "type": "string",
                            "description": "Image type filter (photo, clipart, gif, transparent, line)"
                        },
                        "layout": {
                            "type": "string",
                            "description": "Image layout filter (Square, Tall, Wide)"
                        },
                        "license_image": {
                            "type": "string",
                            "description": "Image license filter"
                        },
                        "resolution": {
                            "type": "string",
                            "description": "Video resolution filter"
                        },
                        "duration": {
                            "type": "string",
                            "description": "Video duration filter"
                        },
                        "license_videos": {
                            "type": "string",
                            "description": "Video license filter"
                        }
                    },
                    "additionalProperties": False
                }
            },
            "required": ["query"],
            "additionalProperties": False
        }
    
    @classmethod
    def get_output_schema(cls) -> Dict[str, Any]:
        """
        Get the JSON schema for tool output.
        
        Returns:
            JSON schema dictionary
        """
        return {
            "type": "object",
            "properties": {
                "success": {
                    "type": "boolean",
                    "description": "Whether the search was successful"
                },
                "search_type": {
                    "type": ["string", "null"],
                    "description": "The search type used"
                },
                "query": {
                    "type": ["string", "null"],
                    "description": "The search query that was executed"
                },
                "results": {
                    "type": "array",
                    "description": "Array of search results",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {
                                "type": "string",
                                "description": "Result title"
                            },
                            "url": {
                                "type": "string",
                                "description": "Result URL"
                            },
                            "snippet": {
                                "type": "string",
                                "description": "Content snippet (text search)"
                            },
                            "image_url": {
                                "type": "string",
                                "description": "Image URL (image search)"
                            },
                            "thumbnail_url": {
                                "type": "string",
                                "description": "Thumbnail URL (image search)"
                            },
                            "video_url": {
                                "type": "string",
                                "description": "Video URL (video search)"
                            },
                            "description": {
                                "type": "string",
                                "description": "Description (video search)"
                            },
                            "date": {
                                "type": "string",
                                "description": "Publication date (news search)"
                            },
                            "news_source": {
                                "type": "string",
                                "description": "News source (news search)"
                            },
                            "authors": {
                                "type": "array",
                                "description": "Book authors (book search)",
                                "items": {"type": "string"}
                            },
                            "isbn": {
                                "type": "string",
                                "description": "ISBN (book search)"
                            },
                            "year": {
                                "type": "string",
                                "description": "Publication year (book search)"
                            }
                        },
                        "additionalProperties": True
                    }
                },
                "total_results": {
                    "type": "integer",
                    "description": "Number of results returned"
                },
                "page": {
                    "type": "integer",
                    "description": "Page number of results"
                },
                "region": {
                    "type": ["string", "null"],
                    "description": "Region used for search"
                },
                "backend": {
                    "type": ["string", "null"],
                    "description": "Backend(s) used for search"
                },
                "execution_time_ms": {
                    "type": "integer",
                    "description": "Execution time in milliseconds"
                },
                "context_length_warning": {
                    "type": "boolean",
                    "description": "Whether the results might be too long for LLM context"
                },
                "error": {
                    "type": ["string", "null"],
                    "description": "Error message if the search failed"
                }
            },
            "required": [
                "success", "results", "total_results", "execution_time_ms", 
                "context_length_warning", "error"
            ]
        }
    
    @classmethod
    def get_config_schema(cls) -> Dict[str, Any]:
        """
        Get the JSON schema for tool configuration.
        
        Returns:
            JSON schema dictionary
        """
        return {
            "type": "object",
            "properties": {
                "timeout": {
                    "type": "integer",
                    "description": "Default request timeout in seconds",
                    "minimum": 1,
                    "maximum": 60,
                    "default": cls.DEFAULT_TIMEOUT
                },
                "max_results": {
                    "type": "integer",
                    "description": "Default maximum number of results",
                    "minimum": 1,
                    "maximum": 100,
                    "default": cls.DEFAULT_MAX_RESULTS
                },
                "region": {
                    "type": "string",
                    "description": "Default region for searches",
                    "default": cls.DEFAULT_REGION
                },
                "safesearch": {
                    "type": "string",
                    "description": "Default safe search setting",
                    "enum": cls.SAFESEARCH_OPTIONS,
                    "default": cls.DEFAULT_SAFESEARCH
                },
                "backend": {
                    "type": "string",
                    "description": "Default search backend",
                    "default": cls.DEFAULT_BACKEND
                },
                "search_type": {
                    "type": "string",
                    "description": "Default search type",
                    "enum": list(cls.SEARCH_TYPES.keys()),
                    "default": cls.DEFAULT_SEARCH_TYPE
                },
                "proxy": {
                    "type": "string",
                    "description": "Proxy configuration (optional)"
                },
                "verify_ssl": {
                    "type": "boolean",
                    "description": "Whether to verify SSL certificates",
                    "default": True
                }
            },
            "additionalProperties": False
        }
