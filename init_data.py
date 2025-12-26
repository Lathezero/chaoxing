# -*- coding: utf-8 -*-
"""
Init Script - Initialize database and create admin user
"""
import sys
import argparse
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from web.db import init_db, get_db
from web.services.auth_service import AuthService
from web.models import User


def create_admin_user(username: str, password: str):
    """Create admin user"""
    with get_db() as db:
        # Check if user already exists
        existing = db.query(User).filter_by(username=username).first()
        if existing:
            print(f"User '{username}' already exists. Skipping...")
            return

        # Create admin user
        user = User(
            username=username,
            password_hash=AuthService.hash_password(password),
            role='admin'
        )
        db.add(user)

        print(f"Admin user created: {username}")
        print(f"Role: {user.role}")
        print(f"User ID: {user.id}")


def main():
    """Initialize database and create admin user"""
    parser = argparse.ArgumentParser(description='Initialize database and create admin user')
    parser.add_argument('--username', '-u', type=str, help='Admin username')
    parser.add_argument('--password', '-p', type=str, help='Admin password')

    args = parser.parse_args()

    print("Initializing database...")
    init_db()
    print("Database initialized successfully.")

    # Check if any users exist
    with get_db() as db:
        user_count = db.query(User).count()

    if user_count == 0:
        if args.username and args.password:
            # Use command line arguments
            if len(args.username) < 3:
                print("Error: Username must be at least 3 characters.")
                return
            if len(args.password) < 6:
                print("Error: Password must be at least 6 characters.")
                return

            print(f"\nCreating admin user...")
            create_admin_user(args.username, args.password)
            print("\nAdmin user created successfully!")
        else:
            print("\nNo users found. Please provide --username and --password to create admin user.")
            print("Example: python init_data.py --username admin --password admin123")
    else:
        print(f"\nDatabase already has {user_count} user(s).")


if __name__ == '__main__':
    main()
