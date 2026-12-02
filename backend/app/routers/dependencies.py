from typing import Annotated

from fastapi import Depends, Path

from app.core.security import get_current_user
from app.models import User

CurrentUser = Annotated[User, Depends(get_current_user)]
PathId = Annotated[int, Path(gt=0, le=2**31 - 1)]
