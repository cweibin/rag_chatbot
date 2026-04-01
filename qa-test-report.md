# QA Test Report - RAG Chatbot Project

**Project:** RAG Chatbot
**Test Date:** 2026-03-27
**QA Engineer:** Senior QA Engineer
**Version:** Backend 0.1.0 / Frontend 0.1.0

---

## Executive Summary

**Project Health Score: FAIR**

The RAG Chatbot project has a solid architectural foundation with well-organized code structure, proper use of modern frameworks (FastAPI, Next.js 14), and good separation of concerns. However, there are several critical bugs and security concerns that must be addressed before production deployment.

| Category | Status | Count |
|----------|--------|-------|
| Critical Issues | Must Fix | 4 |
| Warnings | Should Fix | 12 |
| Suggestions | Nice to Have | 8 |

**Frontend Build Status:** PASSED
- TypeScript compilation: Successful
- No type errors detected
- All pages generated correctly

---

## Critical Issues (Must Fix Before Deployment)

### CRIT-001: Token Response Schema Mismatch

**Location:** `/Users/cweibin/Desktop/claude/test/backend/app/schemas/user.py` (lines 72-78)

**Severity:** Critical
**Type:** Backend / API

**Description:**
The `Token` Pydantic schema requires an `expires_in` field, but the `create_token_pair()` function in `security.py` does not return this value. This will cause a validation error when the `/auth/login` and `/auth/refresh` endpoints are called.

**Evidence:**
```python
# schemas/user.py - Token schema
class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(..., description="Token expiration in seconds")  # REQUIRED

# core/security.py - create_token_pair function
def create_token_pair(user_id: int) -> dict[str, str]:
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        # MISSING: expires_in field
    }
```

**Impact:** All login and token refresh operations will fail with 422 Unprocessable Entity.

**Proposed Solution:**
Add `expires_in` to the return value of `create_token_pair()`:
```python
return {
    "access_token": access_token,
    "refresh_token": refresh_token,
    "token_type": "bearer",
    "expires_in": settings.jwt_access_token_expire_minutes * 60,
}
```

---

### CRIT-002: Wrong Property Access in Streaming Chat

**Location:** `/Users/cweibin/Desktop/claude/test/backend/app/api/chat.py` (line 150)

**Severity:** Critical
**Type:** Backend / Runtime Error

**Description:**
In the `chat_stream` endpoint, the code references `request.request` which does not exist. The correct property is `request.message`.

**Evidence:**
```python
# Line 150 - WRONG
response_text = f"Streaming response for: {request.request}"

# Should be:
response_text = f"Streaming response for: {request.message}"
```

**Impact:** The streaming chat endpoint (`/api/v1/chat/stream`) will crash with AttributeError when called.

**Proposed Solution:**
Change `request.request` to `request.message` on line 150.

---

### CRIT-003: Hardcoded Secret Keys in Configuration

**Location:**
- `/Users/cweibin/Desktop/claude/test/backend/.env.example` (line 42)
- `/Users/cweibin/Desktop/claude/test/frontend/.env.local` (line 8)

**Severity:** Critical
**Type:** Security

**Description:**
Secret keys are exposed in configuration files. While `.env.example` is for documentation, the `.env.local` file contains a development secret that could accidentally be committed or deployed.

**Evidence:**
```bash
# backend/.env.example
JWT_SECRET_KEY=your_super_secret_key_change_in_production

# frontend/.env.local
JWT_SECRET=dev-jwt-secret-key-please-change-in-production
```

**Impact:** If these keys are used in production, attackers could forge JWT tokens and gain unauthorized access.

**Proposed Solution:**
1. Remove `.env.local` from version control (add to .gitignore)
2. Generate cryptographically secure random keys for production
3. Use environment variable injection in production (Kubernetes secrets, AWS Secrets Manager, etc.)
4. Add validation to ensure secrets are changed from defaults in production mode

---

### CRIT-004: Missing Authorization Check on Document Access

**Location:** `/Users/cweibin/Desktop/claude/test/backend/app/api/documents.py` (lines 150-166)

**Severity:** Critical
**Type:** Security / Authorization

**Description:**
The `get_document` endpoint does not verify that the user has access to the document. Any authenticated user can access any document by ID.

**Evidence:**
```python
@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: ActiveUser,
) -> Document:
    result = await db.execute(select(Document).where(Document.id == document_id))
    document = result.scalar_one_or_none()

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    return document  # No ownership check!
```

**Impact:** Users can view documents belonging to other users, leading to data breach.

**Proposed Solution:**
Add ownership check:
```python
# Get the document with knowledge base relation
result = await db.execute(
    select(Document)
    .options(selectinload(Document.knowledge_base))
    .where(Document.id == document_id)
)
document = result.scalar_one_or_none()

if not document:
    raise HTTPException(status_code=404, detail="Document not found")

# Check ownership
if document.knowledge_base.user_id != current_user.id:
    raise HTTPException(status_code=403, detail="Not authorized to access this document")
```

---

## Warnings (Should Fix But Not Blocking)

### WARN-001: Token Blacklisting Not Implemented

**Location:** `/Users/cweibin/Desktop/claude/test/backend/app/api/auth.py` (line 130)

**Description:** The logout endpoint has a TODO comment for token blacklisting. Currently, tokens remain valid until expiration even after logout.

**Risk:** Users cannot truly logout; stolen tokens remain usable until expiration (30 minutes for access tokens, 7 days for refresh tokens).

**Recommendation:** Implement Redis-based token blacklist with TTL matching token expiration.

---

### WARN-002: Rate Limiting Placeholder

**Location:** `/Users/cweibin/Desktop/claude/test/backend/app/core/middleware.py` (lines 49-61)

**Description:** Rate limiting middleware exists but is not implemented. The TODO comment indicates Redis-based implementation is planned.

**Risk:** Application is vulnerable to DoS attacks and API abuse.

**Recommendation:** Implement rate limiting using Redis with sliding window algorithm.

---

### WARN-003: MD5 Used for File Hashing

**Location:** `/Users/cweibin/Desktop/claude/test/backend/app/utils/helpers.py` (lines 20-31)

**Description:** MD5 is used for file hashing, which is cryptographically broken.

**Risk:** Collision attacks could allow duplicate detection bypass.

**Recommendation:** Use SHA-256 for file hashing:
```python
import hashlib
hash_sha256 = hashlib.sha256()
```

---

### WARN-004: Print Statements Instead of Logging

**Location:** `/Users/cweibin/Desktop/claude/test/backend/app/services/rag/retriever.py` (lines 37, 46, 62, 87, 115, 152)

**Description:** Error handling uses `print()` statements instead of proper logging.

**Risk:** Errors may not be captured in production logs; difficult to debug issues.

**Recommendation:** Use Python's logging module:
```python
import logging
logger = logging.getLogger(__name__)
logger.error(f"Error creating collection: {e}")
```

---

### WARN-005: Debug Mode Enabled by Default

**Location:** `/Users/cweibin/Desktop/claude/test/backend/.env.example` (line 4)

**Description:** `DEBUG=true` is set in the example configuration.

**Risk:** Debug mode exposes sensitive information in error responses and enables OpenAPI docs.

**Recommendation:** Set `DEBUG=false` by default and require explicit enablement for development.

---

### WARN-006: CORS Configuration Too Permissive

**Location:** `/Users/cweibin/Desktop/claude/test/backend/app/config.py` (lines 70-71)

**Description:** CORS allows all methods and headers by default.

**Evidence:**
```python
cors_allow_methods: list[str] = ["*"]
cors_allow_headers: list[str] = ["*"]
```

**Risk:** Overly permissive CORS could enable cross-site attacks.

**Recommendation:** Specify exact methods and headers needed:
```python
cors_allow_methods: list[str] = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
cors_allow_headers: list[str] = ["Authorization", "Content-Type"]
```

---

### WARN-007: Tokens Stored in Non-HttpOnly Cookies

**Location:** `/Users/cweibin/Desktop/claude/test/frontend/lib/auth.ts` (lines 11-18)

**Description:** Authentication tokens are stored in JavaScript-accessible cookies (not httpOnly).

**Risk:** XSS attacks can steal authentication tokens.

**Recommendation:** Set tokens as httpOnly cookies from the backend. If client-side storage is needed, consider using short-lived tokens with refresh mechanism.

---

### WARN-008: Missing File Content Validation

**Location:** `/Users/cweibin/Desktop/claude/test/backend/app/api/documents.py` (lines 57-62)

**Description:** File upload only validates extension, not actual content/MIME type.

**Risk:** Malicious files with allowed extensions (e.g., `.pdf`) could be uploaded.

**Recommendation:** Add MIME type validation and magic byte checking:
```python
import magic
mime_type = magic.from_buffer(content[:1024], mime=True)
if mime_type not in ALLOWED_MIME_TYPES:
    raise HTTPException(status_code=400, detail="Invalid file type")
```

---

### WARN-009: Incomplete RAG Implementation

**Location:** `/Users/cweibin/Desktop/claude/test/backend/app/api/chat.py` (lines 77-82)

**Description:** RAG retrieval and LLM calls are not implemented (TODO comments).

**Evidence:**
```python
# TODO: Implement RAG retrieval if knowledge_base_id is set
sources = []

# TODO: Implement actual LLM call
# For now, return a placeholder response
assistant_content = f"This is a placeholder response for: {request.message}"
```

**Impact:** Core chatbot functionality is not operational.

---

### WARN-010: MinIO Default Credentials

**Location:** `/Users/cweibin/Desktop/claude/test/backend/app/config.py` (lines 48-49)

**Description:** Default MinIO credentials are hardcoded.

```python
minio_access_key: str = "minioadmin"
minio_secret_key: str = "minioadmin"
```

**Risk:** If deployed with defaults, storage is publicly accessible.

**Recommendation:** Require MinIO credentials via environment variables without defaults.

---

### WARN-011: API Response Type Mismatch

**Location:** `/Users/cweibin/Desktop/claude/test/frontend/lib/api.ts` (lines 94-107)

**Description:** Frontend expects all API responses to have a `data` wrapper, but backend endpoints return data directly.

**Evidence:**
```typescript
// Frontend expects:
get: <T>(url: string, config?: AxiosRequestConfig): Promise<T> =>
  apiClient.get<ApiResponse<T>>(url, config).then((res) => res.data.data as T),

// But backend returns the object directly, not wrapped in { data: ... }
```

**Impact:** API calls may fail or return undefined values.

**Recommendation:** Either wrap backend responses consistently or update frontend to handle direct responses.

---

### WARN-012: Unused Parameter in Permission Hook

**Location:** `/Users/cweibin/Desktop/claude/test/frontend/stores/authStore.ts` (line 102)

**Description:** The `useHasPermission` hook has an unused parameter.

```typescript
export function useHasPermission(_permission: string): boolean {
  const user = useAuthStore((state) => state.user);
  return !!user;  // _permission is never used
}
```

**Impact:** Permission checking is not actually implemented.

**Recommendation:** Implement actual permission checking logic or remove the parameter.

---

## Suggestions (Nice to Have Improvements)

### INFO-001: Deprecated `substr` Method

**Location:** `/Users/cweibin/Desktop/claude/test/frontend/lib/utils.ts` (line 58)

**Description:** `substr()` is deprecated. Use `substring()` or `slice()` instead.

```typescript
// Current
Math.random().toString(36).substr(2, 9)

// Recommended
Math.random().toString(36).slice(2, 11)
```

---

### INFO-002: Add Database Migration Strategy

**Location:** `/Users/cweibin/Desktop/claude/test/backend/app/database.py`

**Description:** Database tables are created with `create_all()`. For production, consider using Alembic migrations for version-controlled schema changes.

---

### INFO-003: Add Input Sanitization for Chat Messages

**Location:** `/Users/cweibin/Desktop/claude/test/backend/app/api/chat.py`

**Description:** Chat messages are stored without sanitization. Consider sanitizing HTML/script content to prevent stored XSS.

---

### INFO-004: Add Request Validation for Pagination

**Location:** Backend pagination endpoints

**Description:** Add maximum page size limits to prevent memory issues with large result sets.

---

### INFO-005: Implement Proper Error Boundaries

**Location:** `/Users/cweibin/Desktop/claude/test/frontend/components/common/ErrorBoundary.tsx`

**Description:** Error boundary exists but ensure it properly catches and logs all error types for debugging.

---

### INFO-006: Add API Versioning Header

**Location:** Backend API responses

**Description:** Add API version header to responses for future versioning support.

---

### INFO-007: Add Health Check Dependencies

**Location:** `/Users/cweibin/Desktop/claude/test/backend/app/main.py`

**Description:** Health check endpoint should verify database, Redis, and Qdrant connectivity.

---

### INFO-008: Add TypeScript Strict Mode

**Location:** `/Users/cweibin/Desktop/claude/test/frontend/tsconfig.json`

**Description:** Enable `strict: true` for better type safety if not already enabled.

---

## Test Case Summary

| TC ID | Test Case | Priority | Status | Notes |
|-------|-----------|----------|--------|-------|
| TC-001 | User Registration | High | PASS | Schema validates password strength |
| TC-002 | User Login | High | BLOCKED | CRIT-001: Schema mismatch |
| TC-003 | Token Refresh | High | BLOCKED | CRIT-001: Schema mismatch |
| TC-004 | User Logout | Medium | WARNING | Token blacklisting not implemented |
| TC-005 | Create Knowledge Base | High | PASS | Authorization check present |
| TC-006 | List Knowledge Bases | High | PASS | Public/private filtering works |
| TC-007 | Upload Document | High | PASS | File validation present |
| TC-008 | Get Document | High | FAIL | CRIT-004: Missing authorization |
| TC-009 | Create Session | High | PASS | - |
| TC-010 | List Sessions | Medium | PASS | - |
| TC-011 | Chat Non-Streaming | High | PASS | Placeholder response |
| TC-012 | Chat Streaming | High | BLOCKED | CRIT-002: Runtime error |
| TC-013 | Frontend Build | High | PASS | No TypeScript errors |
| TC-014 | SSE Connection | Medium | PASS | Implementation complete |
| TC-015 | Auth Token Storage | Medium | WARNING | WARN-007: Security concern |

---

## Security Assessment Summary

| Security Area | Status | Risk Level |
|---------------|--------|------------|
| Authentication | Fair | Medium |
| Authorization | Poor | High |
| Input Validation | Good | Low |
| Secret Management | Poor | High |
| CORS Configuration | Fair | Medium |
| Token Security | Fair | Medium |
| File Upload Security | Fair | Medium |

---

## Recommendations Priority

1. **Immediate (Before Any Deployment):**
   - Fix CRIT-001: Token schema mismatch
   - Fix CRIT-002: Streaming chat bug
   - Fix CRIT-003: Secret key management
   - Fix CRIT-004: Document authorization

2. **Short Term (Before Production):**
   - Implement token blacklisting
   - Add rate limiting
   - Implement proper logging
   - Add file content validation

3. **Medium Term:**
   - Complete RAG implementation
   - Add comprehensive error handling
   - Implement health check dependencies
   - Add API versioning

---

## Conclusion

The RAG Chatbot project demonstrates good architectural decisions and modern framework usage. However, the identified critical issues prevent the authentication system from functioning correctly and expose security vulnerabilities that must be resolved before any deployment.

**Recommended Actions:**
1. Address all 4 critical issues immediately
2. Implement the security-related warnings before production
3. Complete RAG implementation for core functionality
4. Add comprehensive integration tests

**Overall Assessment:** The codebase shows promise but requires security hardening and bug fixes before production readiness.

---

*Report generated by Senior QA Engineer*
*Test conducted on: 2026-03-27*
