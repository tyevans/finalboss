# Keycloak Setup Guide for FINALBOSS

## Prerequisites
Make sure your Keycloak server is running:
```bash
cd /home/ty/workspace/_finalboss
docker-compose -f docker/compose.keycloak.yml up -d
```

## Step 1: Access Keycloak Admin Console
1. Open your browser and go to: `http://localhost:8080`
2. Click on "Administration Console"
3. Login with:
   - Username: `admin`
   - Password: `admin`

## Step 2: Create a New Realm
1. In the Keycloak admin console, hover over the "Master" dropdown in the top-left
2. Click "Create Realm"
3. Set the realm name to: `finalboss`
4. Click "Create"

## Step 3: Create a Client
1. In the left sidebar, click "Clients"
2. Click "Create client"
3. Fill in the client details:
   - **Client type**: OpenID Connect
   - **Client ID**: `finalboss-client`
   - Click "Next"

4. Configure client authentication:
   - **Client authentication**: OFF (public client)
   - **Authorization**: OFF
   - **Standard flow**: ON
   - **Direct access grants**: ON
   - **Implicit flow**: OFF
   - **Service accounts roles**: OFF
   - Click "Next"

5. Configure login settings:
   - **Root URL**: `http://localhost:3000`
   - **Home URL**: `http://localhost:3000`
   - **Valid redirect URIs**: `http://localhost:3000/*`
   - **Valid post logout redirect URIs**: `http://localhost:3000/*`
   - **Web origins**: `http://localhost:3000`
   - Click "Save"

## Step 4: Create Test Users
1. In the left sidebar, click "Users"
2. Click "Create new user"
3. Fill in user details:
   - **Username**: `testuser`
   - **Email**: `test@finalboss.com`
   - **First name**: `Test`
   - **Last name**: `User`
   - **Email verified**: ON
   - Click "Create"

4. Set user password:
   - Click on the "Credentials" tab
   - Click "Set password"
   - Set password to: `password123`
   - Set "Temporary": OFF
   - Click "Save"

## Step 5: Configure Realm Settings (Optional)
1. In the left sidebar, click "Realm settings"
2. Go to the "Login" tab
3. Configure as needed:
   - **User registration**: ON (if you want users to self-register)
   - **Forgot password**: ON
   - **Remember me**: ON
   - **Email as username**: ON (optional)

## Step 6: Test the Integration
1. Start your React app:
   ```bash
   cd /home/ty/workspace/_finalboss
   npm start
   ```

2. Open `http://localhost:3000` in your browser
3. You should see the login page
4. Click "Sign In with Keycloak"
5. You'll be redirected to Keycloak login
6. Login with:
   - Username: `testuser`
   - Password: `password123`

7. You should be redirected back to your app and see the authenticated dashboard

## Troubleshooting

### Common Issues:

1. **Keycloak not accessible**: Make sure Keycloak is running on port 8080
2. **CORS errors**: Ensure Web origins is set to `http://localhost:3000`
3. **Invalid redirect**: Check that Valid redirect URIs includes `http://localhost:3000/*`
4. **Token errors**: Verify the realm name and client ID match your configuration

### Checking Keycloak Logs:
```bash
docker-compose -f docker/compose.keycloak.yml logs keycloak
```

### Restarting Keycloak:
```bash
docker-compose -f docker/compose.keycloak.yml restart keycloak
```

## Advanced Configuration

### Adding Roles:
1. Go to "Realm roles" in the left sidebar
2. Click "Create role"
3. Add roles like: `admin`, `user`, `manager`
4. Assign roles to users in Users > [username] > Role mapping

### Custom Themes:
1. Create custom login themes in Keycloak
2. Configure in Realm settings > Themes

### Email Configuration:
1. Go to Realm settings > Email
2. Configure SMTP settings for password reset emails

## Next Steps
- Add role-based access control to your React app
- Implement API authentication using Keycloak tokens
- Set up user management features
- Configure production settings for deployment
