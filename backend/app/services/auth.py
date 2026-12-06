from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.repositories.users import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.services.workspaces import WorkspaceService

EMAIL_TAKEN_MESSAGE = "An account with this e-mail already exists"


class AuthService:
    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self.users = UserRepository(db)

    def register(self, request: RegisterRequest) -> TokenResponse:
        email = request.email.lower()
        if self.users.get_by_email(email) is not None:
            raise ConflictError(EMAIL_TAKEN_MESSAGE, code="email_taken")
        user = self.users.add(
            User(email=email, full_name=request.full_name, password_hash=hash_password(request.password))
        )
        WorkspaceService(self.db).add_workspace(owner=user, name=request.workspace_name)
        try:
            self.db.commit()
        except IntegrityError as exc:  # concurrent registration with the same e-mail
            self.db.rollback()
            raise ConflictError(EMAIL_TAKEN_MESSAGE, code="email_taken") from exc
        return self._issue_token(user)

    def login(self, request: LoginRequest) -> TokenResponse:
        user = self.users.get_by_email(request.email)
        # verify_password runs even for unknown e-mails so both cases take the same time.
        if not verify_password(request.password, user.password_hash if user else None) or user is None:
            raise AuthenticationError("Incorrect e-mail or password", code="invalid_credentials")
        return self._issue_token(user)

    def _issue_token(self, user: User) -> TokenResponse:
        token, expires_in = create_access_token(user.id, self.settings)
        return TokenResponse(access_token=token, expires_in=expires_in)
