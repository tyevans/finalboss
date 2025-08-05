# Web Fetch Tool - Modular Architecture

This directory contains the decomposed web fetch tool, broken down into manageable, focused modules.

## Architecture Overview

The web fetch tool has been refactored from a single monolithic file into a modular architecture that follows the single responsibility principle. Each module has a clear, focused purpose.

## Directory Structure

```
web_fetch/
├── __init__.py                 # Main exports
├── web_fetch_tool.py          # Core HTTP fetching logic
├── schemas.py                 # JSON schemas for validation
├── utils.py                   # Utility functions
├── extractors/               # Content extraction strategies
│   ├── __init__.py
│   ├── base.py              # Base extractor interface
│   ├── text.py              # Basic HTML-to-text extraction
│   ├── smart_text.py        # AI-guided content extraction
│   ├── wikipedia.py         # Wikipedia-specific extraction
│   └── summarizer.py        # AI-powered summarization
└── processors/              # Content processing logic
    ├── __init__.py
    └── auto_mode.py         # Automatic strategy selection
```

## Module Responsibilities

### Core Module (`web_fetch_tool.py`)
- HTTP request handling
- Response validation
- Content processing orchestration
- Error handling
- Schema validation

### Extractors (`extractors/`)
All extractors inherit from `BaseExtractor` and implement the extraction interface:

- **TextExtractor**: Basic HTML-to-text conversion using BeautifulSoup
- **SmartTextExtractor**: AI-guided content extraction that analyzes HTML structure
- **WikipediaExtractor**: Specialized extraction for Wikipedia pages
- **Summarizer**: AI-powered content summarization for large content

### Processors (`processors/`)
- **AutoModeProcessor**: Intelligently selects the best extraction strategy based on content characteristics

### Schemas (`schemas.py`)
- Input parameter validation schemas
- Output response schemas
- Configuration schemas
- Centralized schema management

### Utils (`utils.py`)
- URL validation
- Response creation helpers
- Content type utilities
- Common utility functions

## Key Design Principles

### 1. Single Responsibility
Each module has one clear responsibility:
- Extractors focus solely on content extraction
- Processors handle strategy selection
- Utils provide common functionality
- Schemas handle validation

### 2. Dependency Injection
All modules accept configuration and database session through dependency injection, making them testable and flexible.

### 3. Strategy Pattern
The extractor system uses the strategy pattern, allowing for easy addition of new extraction methods without modifying existing code.

### 4. Error Isolation
Each extractor handles its own errors and provides fallbacks, preventing failures in one strategy from breaking the entire system.

### 5. Extensibility
New extractors can be added by:
1. Creating a new class inheriting from `BaseExtractor`
2. Implementing the required methods
3. Adding it to the appropriate processor

## Usage Examples

### Basic Usage
```python
from web_fetch import WebFetchTool

tool = WebFetchTool(config={'timeout': 30}, db_session=session)
result = await tool.execute({'url': 'https://example.com', 'output_mode': 'auto'})
```

### Adding Custom Extractors
```python
from web_fetch.extractors.base import BaseExtractor

class CustomExtractor(BaseExtractor):
    @property
    def name(self):
        return "custom"
    
    @property  
    def description(self):
        return "Custom extraction logic"
    
    async def extract(self, content, url, content_type):
        # Custom extraction logic here
        return processed_content
```

## Benefits of This Architecture

### 1. Maintainability
- Each module is focused and easy to understand
- Changes to one extraction method don't affect others
- Clear separation of concerns

### 2. Testability
- Each component can be tested in isolation
- Dependency injection makes mocking easy
- Clear interfaces for unit testing

### 3. Extensibility
- New extraction strategies can be added without modifying existing code
- Easy to experiment with different approaches
- Plugin-like architecture for extractors

### 4. Reusability
- Extractors can be used independently
- Common functionality is centralized in utils
- Schemas can be reused across different tools

### 5. Performance
- Only required extractors are instantiated
- Auto mode processor selects optimal strategy
- Fallback mechanisms ensure reliability

## Migration Notes

The new modular structure is fully backward compatible. The original `WebFetchTool` class interface remains unchanged, but now uses the modular architecture internally.

### For Existing Code
No changes required - existing code will continue to work as before.

### For New Development
Consider using individual extractors directly for specialized use cases:

```python
from web_fetch.extractors import TextExtractor, WikipediaExtractor

# For Wikipedia content
wiki_extractor = WikipediaExtractor(db_session=session)
content = await wiki_extractor.extract(html_content, url, content_type)

# For general text extraction
text_extractor = TextExtractor()
content = await text_extractor.extract(html_content, url, content_type)
```

## Future Enhancements

The modular architecture makes it easy to add:
- New extraction strategies (PDF, JSON, XML parsers)
- Content optimization (image extraction, link analysis)
- Caching mechanisms
- Performance monitoring
- A/B testing of extraction strategies
