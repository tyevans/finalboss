import React, { useState, useEffect } from 'react';
import apiClient from '../../api';
import OrganizationManagementHeader from './OrganizationManagementHeader';
import OrganizationFilters from './OrganizationFilters';
import OrganizationGrid from './OrganizationGrid';
import CreateOrganizationModal from './CreateOrganizationModal';
import OrganizationDetailsModal from './OrganizationDetailsModal';
import './OrganizationManagement.css';

const OrganizationManagement = ({ currentUser }) => {
  const [organizations, setOrganizations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedOrganization, setSelectedOrganization] = useState(null);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [filterStatus, setFilterStatus] = useState('');
  const [filterRole, setFilterRole] = useState('');
  const [organizationMetrics, setOrganizationMetrics] = useState({});
  const [organizationMembers, setOrganizationMembers] = useState({});

  // Organization roles from the API schema
  const organizationRoles = [
    'owner',
    'admin',
    'member',
    'viewer'
  ];

  const organizationStatuses = [
    'active',
    'suspended',
    'pending'
  ];

  useEffect(() => {
    loadOrganizations();
  }, [filterStatus, filterRole]);

  const loadOrganizations = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const filters = {
        limit: 50
      };
      
      if (filterStatus) filters.status = filterStatus;
      if (filterRole) filters.role = filterRole;

      const organizationsData = await apiClient.organizations.getOrganizations(filters);
      setOrganizations(organizationsData);

      // Load members for each organization
      for (const org of organizationsData) {
        try {
          const members = await apiClient.organizations.getOrganizationMembers(org.id);
          setOrganizationMembers(prev => ({ ...prev, [org.id]: members }));
          
          // Set basic metrics
          setOrganizationMetrics(prev => ({ 
            ...prev, 
            [org.id]: {
              memberCount: members.length,
              createdAt: org.created_at,
              lastActivity: org.updated_at
            }
          }));
        } catch (err) {
          console.warn(`Failed to load members for organization ${org.id}:`, err);
        }
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateOrganization = async (organizationData) => {
    try {
      const newOrganization = await apiClient.organizations.createOrganization(organizationData);
      setOrganizations(prev => [newOrganization, ...prev]);
      setShowCreateForm(false);
    } catch (err) {
      setError(err.message);
      throw err; // Re-throw to let modal handle it
    }
  };

  const handleUpdateOrganization = async (orgId, organizationData) => {
    try {
      const updatedOrganization = await apiClient.organizations.updateOrganization(orgId, organizationData);
      setOrganizations(prev => prev.map(org => 
        org.id === orgId ? updatedOrganization : org
      ));
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDeleteOrganization = async (orgId) => {
    if (window.confirm('Are you sure you want to delete this organization? This action cannot be undone.')) {
      try {
        await apiClient.organizations.deleteOrganization(orgId);
        setOrganizations(prev => prev.filter(org => org.id !== orgId));
        setSelectedOrganization(null);
      } catch (err) {
        setError(err.message);
      }
    }
  };

  const handleInviteMember = async (orgId, email, role) => {
    try {
      await apiClient.organizations.inviteToOrganization(orgId, email, role);
      // Reload organization members
      const members = await apiClient.organizations.getOrganizationMembers(orgId);
      setOrganizationMembers(prev => ({ ...prev, [orgId]: members }));
    } catch (err) {
      setError(err.message);
      throw err; // Re-throw to let modal handle it
    }
  };

  const handleRemoveMember = async (orgId, userId) => {
    try {
      await apiClient.organizations.removeOrganizationMember(orgId, userId);
      // Reload organization members
      const members = await apiClient.organizations.getOrganizationMembers(orgId);
      setOrganizationMembers(prev => ({ ...prev, [orgId]: members }));
    } catch (err) {
      setError(err.message);
    }
  };

  const handleUpdateMemberRole = async (orgId, userId, newRole) => {
    try {
      await apiClient.organizations.updateOrganizationMemberRole(orgId, userId, newRole);
      // Reload organization members
      const members = await apiClient.organizations.getOrganizationMembers(orgId);
      setOrganizationMembers(prev => ({ ...prev, [orgId]: members }));
    } catch (err) {
      setError(err.message);
    }
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  return (
    <div className="main-content">
      <div className="container">
        <OrganizationManagementHeader 
          currentUser={currentUser}
          onCreateOrganization={() => setShowCreateForm(true)}
        />

        <OrganizationFilters
          filterStatus={filterStatus}
          setFilterStatus={setFilterStatus}
          filterRole={filterRole}
          setFilterRole={setFilterRole}
          organizationStatuses={organizationStatuses}
          organizationRoles={organizationRoles}
          onRefresh={loadOrganizations}
          loading={loading}
        />

        {error && (
          <div className="error-container">
            <h3 className="error-title">Error Loading Organizations</h3>
            <p className="error-message">{error}</p>
            <button 
              onClick={() => {
                setError(null);
                loadOrganizations();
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
            <p className="loading-text">Loading organizations...</p>
          </div>
        ) : (
          <OrganizationGrid
            organizations={organizations}
            organizationMetrics={organizationMetrics}
            organizationMembers={organizationMembers}
            onUpdate={handleUpdateOrganization}
            onDelete={handleDeleteOrganization}
            onOrganizationClick={setSelectedOrganization}
            onCreateFirst={() => setShowCreateForm(true)}
            onInviteMember={handleInviteMember}
            onRemoveMember={handleRemoveMember}
            onUpdateMemberRole={handleUpdateMemberRole}
          />
        )}

        {/* Create Organization Modal */}
        {showCreateForm && (
          <CreateOrganizationModal
            onClose={() => setShowCreateForm(false)}
            onCreate={handleCreateOrganization}
            currentUser={currentUser}
          />
        )}

        {/* Organization Details Modal */}
        {selectedOrganization && (
          <OrganizationDetailsModal
            organization={selectedOrganization}
            members={organizationMembers[selectedOrganization.id] || []}
            metrics={organizationMetrics[selectedOrganization.id]}
            onClose={() => setSelectedOrganization(null)}
            onUpdate={handleUpdateOrganization}
            onDelete={handleDeleteOrganization}
            onInviteMember={handleInviteMember}
            onRemoveMember={handleRemoveMember}
            onUpdateMemberRole={handleUpdateMemberRole}
          />
        )}
      </div>
    </div>
  );
};

export default OrganizationManagement;
