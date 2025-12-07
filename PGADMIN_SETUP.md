# pgAdmin Setup Guide

pgAdmin has been added to your Docker Compose setup and is now accessible.

## Access pgAdmin

1. **Open your browser** and navigate to:
   ```
   http://localhost:5050
   ```

2. **Login credentials** (default):
   - **Email**: `admin@admin.com`
   - **Password**: `admin`

   > Note: You can customize these in your `.env` file:
   > ```env
   > PGADMIN_EMAIL=your-email@example.com
   > PGADMIN_PASSWORD=your-secure-password
   > PGADMIN_PORT=5050
   > ```

## Connect to PostgreSQL Database

After logging in, you need to add a server connection:

1. **Right-click** on "Servers" in the left panel
2. Select **"Register" → "Server"**

3. In the **"General"** tab:
   - **Name**: `Tech Jobs DB` (or any name you prefer)

4. In the **"Connection"** tab:
   - **Host name/address**: `db` (this is the service name in docker-compose)
   - **Port**: `5432`
   - **Maintenance database**: `techjobs`
   - **Username**: `techjobs` (or your `POSTGRES_USER` from .env)
   - **Password**: `techjobs` (or your `POSTGRES_PASSWORD` from .env)
   - Check **"Save password"** if you want

5. Click **"Save"**

## Default Database Credentials

If you haven't customized your `.env` file, the default credentials are:
- **Database**: `techjobs`
- **User**: `techjobs`
- **Password**: `techjobs`
- **Host**: `db` (when connecting from pgAdmin)
- **Port**: `5432`

## Change Port (Optional)

If port 5050 is already in use, you can change it in your `.env` file:
```env
PGADMIN_PORT=8080
```

Then restart pgAdmin:
```bash
docker-compose restart pgadmin
```

## Troubleshooting

### Can't connect to database
- Make sure the `db` service is running: `docker-compose ps db`
- Verify you're using `db` as the hostname (not `localhost`)
- Check that the database credentials match your `.env` file

### pgAdmin not accessible
- Check if pgAdmin is running: `docker-compose ps pgadmin`
- Verify the port is correct: `docker-compose ps pgadmin` should show the port mapping
- Check for port conflicts: Make sure port 5050 (or your custom port) isn't in use

### View pgAdmin logs
```bash
docker-compose logs pgadmin
```

## Useful Commands

```bash
# Start pgAdmin
docker-compose up -d pgadmin

# Stop pgAdmin
docker-compose stop pgadmin

# Restart pgAdmin
docker-compose restart pgadmin

# View logs
docker-compose logs -f pgadmin
```

