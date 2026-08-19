# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in this project, please report it responsibly.

**Do NOT open a public GitHub issue for security vulnerabilities.**

Instead, please email the project owner directly with:

- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if any)

## Security Practices

- API keys are stored in `.env` files and never committed to version control
- `.gitignore` excludes all sensitive configuration files
- LLM API keys are sanitized in error logs
- CORS origins are restricted to localhost in development
- No secrets are embedded in source code

## Environment Variables

All API keys and secrets are configured through environment variables:

- `GEMINI_API_KEY` — Google Gemini API key
- `GROQ_API_KEY` — Groq API key
- `TAVILY_API_KEY` — Tavily search API key

See `.env.example` for the full list of required variables.
