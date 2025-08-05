import React, { useState, useEffect } from 'react';
import apiClient from '../../api';
import UserManagementHeader from './UserManagementHeader';
import UserTabs from './UserTabs';
import UserSearch from './UserSearch';
import OrganizationMembersView from './OrganizationMembersView';
import AllUsersView from './AllUsersView';
import InviteUserModal from './InviteUserModal';
import UserDetailsModal from './UserDetailsModal';

const UserManagement = ({ currentOrganization }) => {
  const [users, setUsers] = useState([]);
  const [orgMembers, setOrgMembers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedUser, setSelectedUser] = useState(null);
  const [showInviteForm, setShowInviteForm] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [activeTab, setActiveTab] = useState('members');

  const userRoles = ['owner', 'admin', 'member', 'viewer'];

  useEffect(() => {
    if (currentOrganization) {
      if (activeTab === 'members') {
        loadOrganizationMembers();
      } else {
        loadAllUsers();
      }
    }
  }, [currentOrganization, activeTab]);

  useEffect(() => {
    if (searchQuery && activeTab === 'all-users') {
      searchUsers();
    }
  }, [searchQuery]);

  const loadOrganizationMembers = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const members = await organizationsApi.getOrganizationMembers(currentOrganization.id);
      setOrgMembers(members);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const loadAllUsers = async () => {
    try {
      setLoading(true);
      setError(null);
      
      // TODO: Implement getUsers in usersApi - currently not available in domain API
      const usersData = []; // await apiClient.users.getUsers({ limit: 100 });
      setUsers(usersData);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const searchUsers = async () => {
    if (!searchQuery.trim()) {
      loadAllUsers();
      return;
    }

    try {
      setLoading(true);
      // TODO: Implement searchUsers in usersApi - currently not available in domain API
      const searchResults = []; // await apiClient.users.searchUsers(searchQuery, { limit: 50 });
      setUsers(searchResults);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleInviteUser = async (email, role) => {
    try {
      await organizationsApi.inviteToOrganization(currentOrganization.id, email, role);
      setShowInviteForm(false);
      loadOrganizationMembers();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleAddUserToOrg = async (userId, role) => {
    try {
      await organizationsApi.addOrganizationMember(currentOrganization.id, userId, role);
      loadOrganizationMembers();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleUpdateUserRole = async (userId, role) => {
    try {
      await organizationsApi.updateOrganizationMemberRole(currentOrganization.id, userId, role);
      setOrgMembers(prev => prev.map(member => 
        member.user_id === userId ? { ...member, role } : member
      ));
    } catch (err) {
      setError(err.message);
    }
  };

  const handleRemoveUser = async (userId) => {
    if (window.confirm('Are you sure you want to remove this user from the organization?')) {
      try {
        await organizationsApi.removeOrganizationMember(currentOrganization.id, userId);
        setOrgMembers(prev => prev.filter(member => member.user_id !== userId));
        setSelectedUser(null);
      } catch (err) {
        setError(err.message);
      }
    }
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'Never';
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const getRoleColor = (role) => {
    const colors = {
      owner: '#f59e0b',
      admin: '#ef4444',
      member: '#3b82f6',
      viewer: '#6b7280'
    };
    return colors[role] || '#6b7280';
  };

  if (!currentOrganization) {
    return (
      <div className="main-content">
        <div className="container">
          <div className="empty-state">
            <div className="empty-state-icon">👥</div>
            <h3 className="empty-state-title">Select an Organization</h3>
            <p className="empty-state-description">Choose an organization to manage its users.</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="main-content">
      <div className="container">
        <UserManagementHeader 
          currentOrganization={currentOrganization}
          onInviteUser={() => setShowInviteForm(true)}
        />

        <UserTabs 
          activeTab={activeTab}
          onTabChange={setActiveTab}
          memberCount={orgMembers.length}
        />

        {activeTab === 'all-users' && (
          <UserSearch 
            searchQuery={searchQuery}
            onSearchChange={setSearchQuery}
          />
        )}

        {error && (
          <div className="error-container">
            <h3 className="error-title">Error Loading Users</h3>
            <p className="error-message">{error}</p>
            <button 
              onClick={() => {
                setError(null);
                if (activeTab === 'members') {
                  loadOrganizationMembers();
                } else {
                  loadAllUsers();
                }
              }} 
              className="btn btn-primary"
            >
              Try Again
            </button>
          </div>
        )}

        {loading ? (
          <div className="loading-container">
            <div className="loading-spinner"></div>
            <p className="loading-text">Loading users...</p>
          </div>
        ) : (
          <div className="users-content">
            {activeTab === 'members' ? (
              <OrganizationMembersView 
                members={orgMembers}
                onUpdateRole={handleUpdateUserRole}
                onRemoveUser={handleRemoveUser}
                onSelectUser={setSelectedUser}
                getRoleColor={getRoleColor}
                formatDate={formatDate}
              />
            ) : (
              <AllUsersView 
                users={users}
                currentOrganization={currentOrganization}
                orgMembers={orgMembers}
                onAddUser={handleAddUserToOrg}
                onSelectUser={setSelectedUser}
                searchQuery={searchQuery}
                formatDate={formatDate}
              />
            )}
          </div>
        )}

        {showInviteForm && (
          <InviteUserModal
            onClose={() => setShowInviteForm(false)}
            onInvite={handleInviteUser}
            userRoles={userRoles}
            currentOrganization={currentOrganization}
          />
        )}

        {selectedUser && (
          <UserDetailsModal
            user={selectedUser}
            member={activeTab === 'members' ? orgMembers.find(m => m.user_id === selectedUser.id || m.user?.id === selectedUser.id) : null}
            onClose={() => setSelectedUser(null)}
            onUpdateRole={activeTab === 'members' ? handleUpdateUserRole : null}
            onRemoveUser={activeTab === 'members' ? handleRemoveUser : null}
            onAddUser={activeTab === 'all-users' ? handleAddUserToOrg : null}
            currentOrganization={currentOrganization}
            orgMembers={orgMembers}
            getRoleColor={getRoleColor}
            formatDate={formatDate}
          />
        )}
      </div>
    </div>
  );
};

export default UserManagement;
