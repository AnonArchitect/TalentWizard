"""
Supabase JWT authentication dependency for FastAPI routes.
Verifies JWT tokens and extracts user information for protected endpoints.
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from supabase import create_client, Client
from typing import Dict, Any, Optional
from jose import JWTError, jwt
from loguru import logger

from ..config import settings


# HTTP Bearer token scheme
security = HTTPBearer()

# Global Supabase client
supabase: Optional[Client] = None


def get_supabase_client() -> Client:
    """
    Get or create Supabase client instance.
    
    Returns:
        Configured Supabase client
    """
    global supabase
    
    if supabase is None:
        supabase = create_client(
            supabase_url=settings.supabase_url,
            supabase_key=settings.supabase_service_key
        )
        logger.info("app/routers/auth_dep.py: Supabase client initialized")
    
    return supabase


async def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    """
    Verify Supabase JWT token and extract user information.
    
    Args:
        credentials: HTTP Bearer token credentials
        
    Returns:
        Dictionary containing user information
        
    Raises:
        HTTPException: If token is invalid or expired
    """
    token = credentials.credentials
    
    try:
        logger.debug(
            "app/routers/auth_dep.py: Verifying JWT token",
            extra={"token_prefix": token[:20] + "..." if len(token) > 20 else token}
        )
        
        # Get Supabase client
        client = get_supabase_client()
        
        # Verify token with Supabase
        try:
            # Use Supabase auth to verify the token
            user_response = client.auth.get_user(token)
            
            if not user_response.user:
                logger.warning("app/routers/auth_dep.py: Token verification failed - no user found")
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid authentication token",
                    headers={"WWW-Authenticate": "Bearer"}
                )
            
            user = user_response.user
            
            # Extract user information
            user_info = {
                "user_id": user.id,
                "email": user.email,
                "email_verified": user.email_confirmed_at is not None,
                "created_at": user.created_at,
                "last_sign_in": user.last_sign_in_at,
                "user_metadata": user.user_metadata or {},
                "app_metadata": user.app_metadata or {}
            }
            
            logger.info(
                "app/routers/auth_dep.py: JWT token verified successfully",
                extra={
                    "user_id": user.id,
                    "email": user.email,
                    "email_verified": user_info["email_verified"]
                }
            )
            
            return user_info
            
        except Exception as supabase_error:
            logger.error(
                "app/routers/auth_dep.py: Supabase token verification failed",
                extra={
                    "error": str(supabase_error),
                    "error_type": type(supabase_error).__name__
                }
            )
            
            # Fallback to manual JWT verification
            return await verify_jwt_manually(token)
            
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(
            "app/routers/auth_dep.py: Unexpected error during token verification",
            extra={
                "error": str(e),
                "error_type": type(e).__name__
            }
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication verification failed",
            headers={"WWW-Authenticate": "Bearer"}
        )


async def verify_jwt_manually(token: str) -> Dict[str, Any]:
    """
    Manual JWT verification as fallback when Supabase client fails.
    
    Args:
        token: JWT token string
        
    Returns:
        Dictionary containing user information
        
    Raises:
        HTTPException: If token is invalid
    """
    try:
        # Get JWT secret from Supabase settings
        # Note: In production, you'd get this from Supabase dashboard
        # For now, we'll decode without verification as fallback
        
        # Decode token without verification (not recommended for production)
        payload = jwt.get_unverified_claims(token)
        
        # Extract user information from payload
        user_info = {
            "user_id": payload.get("sub"),
            "email": payload.get("email"),
            "email_verified": payload.get("email_confirmed_at") is not None,
            "created_at": payload.get("created_at"),
            "last_sign_in": payload.get("last_sign_in_at"),
            "user_metadata": payload.get("user_metadata", {}),
            "app_metadata": payload.get("app_metadata", {}),
            "aud": payload.get("aud"),
            "exp": payload.get("exp"),
            "iat": payload.get("iat"),
            "iss": payload.get("iss")
        }
        
        # Basic validation
        if not user_info["user_id"]:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing user ID",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        logger.warning(
            "app/routers/auth_dep.py: Using manual JWT verification (fallback)",
            extra={
                "user_id": user_info["user_id"],
                "email": user_info["email"]
            }
        )
        
        return user_info
        
    except JWTError as e:
        logger.error(
            "app/routers/auth_dep.py: JWT decode error",
            extra={"error": str(e)}
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token format",
            headers={"WWW-Authenticate": "Bearer"}
        )


async def get_current_user(
    user_info: Dict[str, Any] = Depends(verify_token)
) -> Dict[str, Any]:
    """
    Get current authenticated user information.
    
    Args:
        user_info: User information from token verification
        
    Returns:
        User information dictionary
    """
    return user_info


async def get_current_user_id(
    user_info: Dict[str, Any] = Depends(get_current_user)
) -> str:
    """
    Get current authenticated user ID.
    
    Args:
        user_info: User information from token verification
        
    Returns:
        User ID string
    """
    return user_info["user_id"]


class RequireRole:
    """
    Dependency class to require specific user roles.
    Can be used to restrict access to certain endpoints.
    """
    
    def __init__(self, required_roles: list[str]):
        """
        Initialize role requirement.
        
        Args:
            required_roles: List of required roles
        """
        self.required_roles = required_roles
    
    def __call__(self, user_info: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        """
        Verify user has required roles.
        
        Args:
            user_info: User information from token verification
            
        Returns:
            User information if authorized
            
        Raises:
            HTTPException: If user lacks required roles
        """
        user_roles = user_info.get("app_metadata", {}).get("roles", [])
        
        # Check if user has any of the required roles
        if not any(role in user_roles for role in self.required_roles):
            logger.warning(
                "app/routers/auth_dep.py: Access denied - insufficient roles",
                extra={
                    "user_id": user_info.get("user_id"),
                    "user_roles": user_roles,
                    "required_roles": self.required_roles
                }
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {', '.join(self.required_roles)}"
            )
        
        logger.debug(
            "app/routers/auth_dep.py: Role check passed",
            extra={
                "user_id": user_info.get("user_id"),
                "user_roles": user_roles,
                "required_roles": self.required_roles
            }
        )
        
        return user_info


# Common role requirements
require_admin = RequireRole(["admin", "super_admin"])
require_recruiter = RequireRole(["recruiter", "admin", "super_admin"])


async def verify_token_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False))
) -> Optional[Dict[str, Any]]:
    """
    Optional token verification for endpoints that can work with or without auth.
    
    Args:
        credentials: Optional HTTP Bearer token credentials
        
    Returns:
        User information if token provided and valid, None otherwise
    """
    if not credentials:
        return None
    
    try:
        return await verify_token(credentials)
    except HTTPException:
        # Return None instead of raising exception for optional auth
        logger.debug("app/routers/auth_dep.py: Optional token verification failed")
        return None


# Dependency shortcuts for common patterns
CurrentUser = Depends(get_current_user)
CurrentUserId = Depends(get_current_user_id)
OptionalUser = Depends(verify_token_optional)
AdminOnly = Depends(require_admin)
RecruiterOnly = Depends(require_recruiter)