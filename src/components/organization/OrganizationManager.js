import React, { useState, useEffect } from 'react';
import { apiClient } from '../../apiClient';
import OrganizationList from './OrganizationList';
import OrganizationDetails from './OrganizationDetails';
import MembersList from './MembersList';
import CreateOrganizationModal from './CreateOrganizationModal';
import InviteMemberModal from './InviteMemberModal';

const OrganizationManager = ({ onOrganizationChange }) => {
  const [organizations, setOrganizations] = useState([]);
  const [selectedOrg, setSelectedOrg] = useState(null);
  const [members, setMembers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [showInviteForm, setShowInviteForm] = useState(false);

  useEffect(() => {
    loadOrganizations();
  }, []);

  useEffect(() => {
    if (selectedOrg) {
      loadOrganizationMembers(selectedOrg.id);
    }
  }, [selectedOrg]);

  const loadOrganizations = async () => {
    try {
      setLoading(true);
      const orgs = await apiClient.getOrganizations();
      // Ensure orgs is always an array
      const orgsArray = Array.isArray(orgs) ? orgs : [];
      setOrganizations(orgsArray);
      if (orgsArray.length > 0 && !selectedOrg) {
        setSelectedOrg(orgsArray[0]);
      }
    } catch (err) {
      setError('Failed to load organizations');
      console.error('Error loading organizations:', err);
      // Set empty array on error
      setOrganizations([]);
    } finally {
      setLoading(false);
    }
  };

  const loadOrganizationMembers = async (orgId) => {
    try {
      const orgMembers = await apiClient.getOrganizationMembers(orgId);
      // Ensure members is always an array
      const membersArray = Array.isArray(orgMembers) ? orgMembers : [];
      setMembers(membersArray);
    } catch (err) {
      console.error('Error loading organization members:', err);
      // Set empty array on error
      setMembers([]);
    }
  };

  const handleCreateOrganization = async (formData) => {
    try {
      const createdOrg = await apiClient.createOrganization(formData);
      setOrganizations([...organizations, createdOrg]);
      setShowCreateForm(false);
      setSelectedOrg(createdOrg);
      
      // Notify parent component about the change
      if (onOrganizationChange) {
        onOrganizationChange();
      }
    } catch (err) {
      setError('Failed to create organization');
      console.error('Error creating organization:', err);
      throw err; // Re-throw to let modal handle it
    }
  };

  const handleInviteMember = async (email, role) => {
    if (!selectedOrg) return;
    
    try {
      await apiClient.inviteToOrganization(selectedOrg.id, email, role);
      setShowInviteForm(false);
      // Reload members to show the invitation
      loadOrganizationMembers(selectedOrg.id);
    } catch (err) {
      setError('Failed to invite member');
      console.error('Error inviting member:', err);
      throw err; // Re-throw to let modal handle it
    }
  };

  const handleRemoveMember = async (userId) => {
    if (!selectedOrg) return;
    
    try {
      await apiClient.removeOrganizationMember(selectedOrg.id, userId);
      loadOrganizationMembers(selectedOrg.id);
    } catch (err) {
      setError('Failed to remove member');
      console.error('Error removing member:', err);
    }
  };

  const handleUpdateMemberRole = async (userId, newRole) => {
    if (!selectedOrg) return;
    
    try {
      await apiClient.updateOrganizationMemberRole(selectedOrg.id, userId, newRole);
      loadOrganizationMembers(selectedOrg.id);
    } catch (err) {
      setError('Failed to update member role');
      console.error('Error updating member role:', err);
    }
  };

  if (loading) {
    return (
      <div className="loading-container">
        <div className="loading-spinner"></div>
        <div className="loading-text">Loading organizations...</div>
      </div>
    );
  }

  return (
    <div className="container">
      {error && (
        <div className="card card-danger" style={{ marginBottom: 'var(--space-6)' }}>
          <div className="flex justify-between items-center">
            <span>{error}</span>
            <button 
              className="btn btn-sm btn-danger" 
              onClick={() => setError(null)}
              title="Dismiss error"
            >
              ×
            </button>
          </div>
        </div>
      )}

      <div className="section-header">
        <div>
          <h2 className="section-title">🏢 Organization Management</h2>
          <p className="section-subtitle">Manage your organizations and team members</p>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-8">
        <div className="grid-span-1">
          <OrganizationList
            organizations={organizations}
            selectedOrg={selectedOrg}
            onOrganizationSelect={setSelectedOrg}
            onCreateClick={() => setShowCreateForm(true)}
          />
        </div>

        <div className="grid-span-2">
          <OrganizationDetails
            organization={selectedOrg}
            memberCount={members.length}
          />

          {selectedOrg && (
            <div style={{ marginTop: 'var(--space-6)' }}>
              <MembersList
                members={members}
                organization={selectedOrg}
                onInviteClick={() => setShowInviteForm(true)}
                onRemoveMember={handleRemoveMember}
                onUpdateMemberRole={handleUpdateMemberRole}
              />
            </div>
          )}
        </div>
      </div>

      <CreateOrganizationModal
        isOpen={showCreateForm}
        onClose={() => setShowCreateForm(false)}
        onSubmit={handleCreateOrganization}
      />

      <InviteMemberModal
        isOpen={showInviteForm}
        onClose={() => setShowInviteForm(false)}
        onSubmit={handleInviteMember}
        organization={selectedOrg}
      />
    </div>
  );
};

export default OrganizationManager;
