import json
import logging

logger = logging.getLogger(__name__)

# This is the "AI Knowledge Base" for common vulnerabilities
SECURITY_KNOWLEDGE = {
    "XSS": {
        "explanation": "Cross-Site Scripting (XSS) allows an attacker to execute malicious scripts in a user's browser. This typically happens when untrusted data is included in a web page without proper validation or escaping.",
        "impact": "Attackers can steal session cookies, hijack user accounts, or deface websites.",
        "fix": "Use a secure templating engine that escapes all output by default. In React, this is done automatically for most cases. For manual escaping, use a library like DOMPurify."
    },
    "SQLi": {
        "explanation": "SQL Injection occurs when an attacker can interfere with the queries that an application makes to its database. It typically allows an attacker to view data they are not normally able to retrieve.",
        "impact": "Full database compromise, unauthorized access to user data, and even absolute control over the server.",
        "fix": "Always use Parameterized Queries (Prepared Statements). Never concatenate user input directly into SQL strings."
    },
    "CSRF": {
        "explanation": "Cross-Site Request Forgery (CSRF) forces an authenticated user to execute unwanted actions on a web application in which they are currently authenticated.",
        "impact": "Change of password, email, or unauthorized transfers without the user's consent.",
        "fix": "Implement Anti-CSRF tokens (Synchronizer Token Pattern) for all state-changing requests (POST, PUT, DELETE)."
    },
    "CORS": {
        "explanation": "Cross-Origin Resource Sharing (CORS) misconfigurations can allow unauthorized domains to access sensitive information or interact with the API.",
        "impact": "Unauthorized access to data typically protected by the Same-Origin Policy.",
        "fix": "Do not use 'Access-Control-Allow-Origin: *' for authenticated endpoints. Specify exact allowed origins."
    }
}

class TriageEngine:
    @staticmethod
    def explain_finding(title, description, severity):
        title_lower = title.lower()
        
        # Simple heuristic matching for AI-like explanation
        key = None
        if "sql" in title_lower: key = "SQLi"
        elif "xss" in title_lower or "cross-site scripting" in title_lower: key = "XSS"
        elif "csrf" in title_lower or "cross-site request forgery" in title_lower: key = "CSRF"
        elif "cors" in title_lower or "cross-origin" in title_lower: key = "CORS"
        
        if key:
            knowledge = SECURITY_KNOWLEDGE[key]
            return {
                "ai_explanation": knowledge["explanation"],
                "impact": knowledge["impact"],
                "remediation_plan": knowledge["fix"],
                "expert_verdict": f"The '{title}' vulnerability presents a {severity} risk to the platform and should be addressed immediately."
            }
        else:
            return {
                "ai_explanation": f"This finding, titled '{title}', indicates a potential security misconfiguration. {description}",
                "impact": f"The severity of this issue is {severity}, meaning it should be analyzed for potential exploitation pathways.",
                "remediation_plan": "Follow best practices for the specific technology stack to harden this endpoint.",
                "expert_verdict": f"Preliminary analysis suggests '{title}' requires further investigation to confirm its exploitability."
            }
