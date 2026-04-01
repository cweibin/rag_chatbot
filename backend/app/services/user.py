"""User service."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException, NotFoundException
from app.core.security import get_password_hash
from app.models.user import User
from app.schemas.user import UserUpdate


class UserService:
    """Service for user operations."""

    @staticmethod
    async def get_user_by_id(db: AsyncSession, user_id: int) -> User:
        """Get user by ID."""
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            raise NotFoundException("User", user_id)
        return user

    @staticmethod
    async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
        """Get user by email."""
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_user_by_username(db: AsyncSession, username: str) -> User | None:
        """Get user by username."""
        result = await db.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()

    @staticmethod
    async def update_user(
        db: AsyncSession,
        user: User,
        update_data: UserUpdate,
    ) -> User:
        """Update user information."""
        data = update_data.model_dump(exclude_unset=True)

        # Handle password update
        if "password" in data:
            data["hashed_password"] = get_password_hash(data.pop("password"))

        # Check for email uniqueness
        if "email" in data and data["email"] != user.email:
            existing = await UserService.get_user_by_email(db, data["email"])
            if existing:
                raise BadRequestException("Email already registered")

        # Check for username uniqueness
        if "username" in data and data["username"] != user.username:
            existing = await UserService.get_user_by_username(db, data["username"])
            if existing:
                raise BadRequestException("Username already taken")

        for field, value in data.items():
            setattr(user, field, value)

        await db.commit()
        await db.refresh(user)
        return user

    @staticmethod
    async def delete_user(db: AsyncSession, user: User) -> None:
        """Delete user."""
        await db.delete(user)
        await db.commit()

    @staticmethod
    async def deactivate_user(db: AsyncSession, user: User) -> User:
        """Deactivate user account."""
        user.is_active = False
        await db.commit()
        await db.refresh(user)
        return user
