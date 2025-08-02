import React, { useState } from 'react';

const CreateOrganizationModal = ({ 
  onClose, 
  onCreate 
}) => {
  const [formData, setFormData] = useState({
    name: '',
    slug: '',
    description: '',
    website_url: '',
    subscription_tier: 'free',
    max_users: 10
  });

  const generateSlug = (name) => {
    return name.toLowerCase()
      .replace(/[^a-z0-9\s-]/g, '')
      .replace(/\s+/g, '-')
      .replace(/-+/g, '-')
      .trim('-');
  };

  const handleNameChange = (name) => {
    setFormData({
      ...formData,
      name,
      slug: generateSlug(name)
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await onCreate(formData);
      // Reset form on successful submission
      setFormData({
        name: '',
        slug: '',
        description: '',
        website_url: '',
        subscription_tier: 'free',
        max_users: 10
      });
    } catch (error) {
      console.error('Error creating organization:', error);
    }
  };

  const handleClose = () => {
    // Reset form when closing
    setFormData({
      name: '',
      slug: '',
      description: '',
      website_url: '',
      subscription_tier: 'free',
      max_users: 10
    });
    onClose();
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content modal-lg" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h3>🏢 Create New Organization</h3>
          <button className="modal-close-btn" onClick={handleClose}>×</button>
        </div>
        
        <form onSubmit={handleSubmit} className="modal-form modal-body">
          <div className="modal-grid modal-grid-cols-2">
            <div className="modal-form-group">
              <label htmlFor="org-name" className="form-label">Organization Name *</label>
              <input
                id="org-name"
                type="text"
                className="form-input"
                placeholder="Enter organization name"
                value={formData.name}
                onChange={(e) => handleNameChange(e.target.value)}
                required
                autoComplete="organization"
              />
            </div>
            
            <div className="modal-form-group">
              <label htmlFor="org-slug" className="form-label">Slug (URL identifier) *</label>
              <input
                id="org-slug"
                type="text"
                className="form-input"
                placeholder="organization-slug"
                value={formData.slug}
                onChange={(e) => setFormData({...formData, slug: e.target.value})}
                required
                pattern="^[a-z0-9]+(?:-[a-z0-9]+)*$"
                title="Slug can only contain lowercase letters, numbers, and hyphens"
              />
              <div className="modal-form-help">Lowercase letters, numbers, and hyphens only</div>
            </div>

            <div className="modal-form-group full-width">
              <label htmlFor="org-description" className="form-label">Description</label>
              <textarea
                id="org-description"
                className="form-input"
                placeholder="Describe your organization's purpose and goals"
                value={formData.description}
                onChange={(e) => setFormData({...formData, description: e.target.value})}
                rows="3"
              />
            </div>

            <div className="modal-form-group full-width">
              <label htmlFor="org-website" className="form-label">Website URL</label>
              <input
                id="org-website"
                type="url"
                className="form-input"
                placeholder="https://your-organization.com"
                value={formData.website_url}
                onChange={(e) => setFormData({...formData, website_url: e.target.value})}
              />
            </div>

            <div className="modal-form-group">
              <label htmlFor="subscription-tier" className="form-label">Subscription Tier</label>
              <select
                id="subscription-tier"
                className="form-select"
                value={formData.subscription_tier}
                onChange={(e) => setFormData({...formData, subscription_tier: e.target.value})}
              >
                <option value="free">Free</option>
                <option value="pro">Pro</option>
                <option value="enterprise">Enterprise</option>
              </select>
            </div>

            <div className="modal-form-group">
              <label htmlFor="max-users" className="form-label">Max Users</label>
              <input
                id="max-users"
                type="number"
                className="form-input"
                min="1"
                max="1000"
                value={formData.max_users}
                onChange={(e) => setFormData({...formData, max_users: parseInt(e.target.value) || 1})}
              />
              <div className="modal-form-help">1 - 1000 users</div>
            </div>
          </div>

          <div className="modal-actions">
            <button type="button" className="btn btn-secondary" onClick={handleClose}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary">
              Create Organization
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default CreateOrganizationModal;
