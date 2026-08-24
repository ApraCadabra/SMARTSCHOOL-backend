"""Interactive command for creating the first administrator safely."""

import argparse
import asyncio
from getpass import getpass

from pydantic import EmailStr, TypeAdapter

from app.core.exceptions import ApplicationError
from app.db.session import async_session_maker, engine
from app.services.bootstrap import BootstrapService


async def bootstrap(email: str, name: str, password: str) -> int:
    async with async_session_maker() as session:
        try:
            admin = await BootstrapService(session).create_initial_admin(
                email=email,
                name=name,
                password=password,
            )
            await session.commit()
        except ApplicationError as exc:
            await session.rollback()
            print(exc.message)
            return 1
        finally:
            await engine.dispose()
    print(f"Created initial administrator {admin.email}")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Create the first SmartSchool administrator")
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True)
    arguments = parser.parse_args()
    email = str(TypeAdapter(EmailStr).validate_python(arguments.email))
    password = getpass("Initial administrator password: ")
    if not 8 <= len(password) <= 128:
        parser.error("password must be between 8 and 128 characters")
    raise SystemExit(asyncio.run(bootstrap(email, arguments.name, password)))


if __name__ == "__main__":
    main()
