# Scientific Literature Monitoring Platform - Seeding Script

This script seeds the database with the required stakeholders for the production environment.
It ensures that:
1. Users exist (Ashokkumar, Anandajothi, Farwesh, Vinod Kumar, Naveen Kumar).
2. Users have valid passwords (default: 'password123', should be changed).
3. Users have 'premium' role.
4. Users have their specific Therapeutic Areas assigned in AlertPreferences.

Usage:
    python -m app.seed_users
