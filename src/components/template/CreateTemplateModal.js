import React, { useState } from 'react';

const CreateTemplateModal = ({ 
  onClose, 
  onCreate, 
  templateTypes, 
  templateCategories, 
  currentUser 
}) => {
  console.log('CreateTemplateModal - currentUser:', currentUser);
  console.log('CreateTemplateModal - user roles:', currentUser?.roles);
  
  // Check if user has permission to create templates
  const canCreateTemplates = currentUser?.roles?.includes('admin') || 
                            currentUser?.roles?.includes('template_manager');
  
  console.log('Can create templates:', canCreateTemplates);
  const [formData, setFormData] = useState({
    name: '',
    slug: '',
    description: '',
    version: '1.0.0',
    template_type: '',
    category: '',
    icon_url: '',
    preview_image_url: '',
    documentation_url: '',
    features: '',
    required_resources: '',
    optional_resources: '',
    supported_agent_types: '',
    min_memory_mb: '',
    max_memory_mb: '',
    min_cpu_cores: '',
    max_cpu_cores: '',
    is_public: true,
    is_active: true
  });

  const [activeTab, setActiveTab] = useState('basic');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    
    try {
      // Validate required fields
      if (!formData.name.trim()) {
        throw new Error('Template name is required');
      }
      
      if (!formData.template_type) {
        throw new Error('Template type is required');
      }
      
      // Generate slug from name if not provided - ensure it matches backend pattern ^[a-z0-9-]+$
      const slug = formData.slug || formData.name.toLowerCase()
        .replace(/[^a-z0-9\s-]/g, '') // Remove invalid characters
        .replace(/\s+/g, '-') // Replace spaces with hyphens
        .replace(/-+/g, '-') // Replace multiple consecutive hyphens with single
        .replace(/^-+|-+$/g, '') // Remove leading/trailing hyphens
        .trim();
      
      // Validate slug
      if (!slug || !slug.match(/^[a-z0-9-]+$/)) {
        throw new Error('Invalid template name. Please use only letters, numbers, and spaces.');
      }

      // Process array fields
      const processedData = {
        ...formData,
        slug,
        template_type: formData.template_type || 'custom', // Fallback to 'custom' if not set
        features: formData.features ? formData.features.split(',').map(f => f.trim()).filter(f => f) : [],
        required_resources: formData.required_resources ? formData.required_resources.split(',').map(r => r.trim()).filter(r => r) : [],
        optional_resources: formData.optional_resources ? formData.optional_resources.split(',').map(r => r.trim()).filter(r => r) : [],
        supported_agent_types: formData.supported_agent_types ? formData.supported_agent_types.split(',').map(t => t.trim()).filter(t => t) : [],
        min_memory_mb: formData.min_memory_mb ? parseInt(formData.min_memory_mb) : null,
        max_memory_mb: formData.max_memory_mb ? parseInt(formData.max_memory_mb) : null,
        min_cpu_cores: formData.min_cpu_cores ? Math.round(parseFloat(formData.min_cpu_cores)) : null,
        max_cpu_cores: formData.max_cpu_cores ? Math.round(parseFloat(formData.max_cpu_cores)) : null,
      };

      // Remove empty strings and set defaults for required fields
      Object.keys(processedData).forEach(key => {
        if (processedData[key] === '') {
          processedData[key] = null;
        }
      });

      console.log('Submitting template data:', processedData);
      await onCreate(processedData);
    } catch (error) {
      console.error('Failed to create template:', error);
      setError(error.message || 'Unknown error');
    } finally {
      setLoading(false);
    }
  };  const tabs = [
    { id: 'basic', label: 'Basic Info', icon: '📝' },
    { id: 'config', label: 'Configuration', icon: '⚙️' },
    { id: 'resources', label: 'Resources', icon: '📦' },
    { id: 'advanced', label: 'Advanced', icon: '🔧' }
  ];

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content modal-xl" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>Create Project Template</h2>
          <button className="modal-close-btn" onClick={onClose}>✕</button>
        </div>
        
        <div className="modal-tabs">
          {tabs.map(tab => (
            <button
              key={tab.id}
              className={`modal-tab ${activeTab === tab.id ? 'active' : ''}`}
              onClick={() => setActiveTab(tab.id)}
            >
              <span className="tab-icon">{tab.icon}</span>
              {tab.label}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit}>
          {!canCreateTemplates && (
            <div style={{ 
              backgroundColor: '#fff3cd', 
              border: '1px solid #ffeaa7', 
              padding: '10px', 
              borderRadius: '4px', 
              margin: '10px 0',
              color: '#856404'
            }}>
              <strong>Warning:</strong> You may not have permission to create templates. Admin or template_manager role required.
            </div>
          )}
          
          {error && (
            <div style={{ 
              backgroundColor: '#fee', 
              border: '1px solid #fcc', 
              padding: '10px', 
              borderRadius: '4px', 
              margin: '10px 0',
              color: '#d00'
            }}>
              <strong>Error:</strong> {error}
            </div>
          )}
          
          <div className="modal-body">
            {activeTab === 'basic' && (
              <div className="modal-grid modal-grid-cols-2">
                <div className="modal-form-group">
                  <label htmlFor="name" className="form-label">Template Name *</label>
                  <input
                    type="text"
                    id="name"
                    className="form-input"
                    value={formData.name}
                    onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
                    required
                    placeholder="AI Chat Assistant"
                  />
                </div>

                <div className="modal-form-group">
                  <label htmlFor="slug" className="form-label">Slug</label>
                  <input
                    type="text"
                    id="slug"
                    className="form-input"
                    value={formData.slug}
                    onChange={(e) => setFormData(prev => ({ ...prev, slug: e.target.value }))}
                    placeholder="auto-generated-from-name"
                  />
                </div>

                <div className="modal-form-group">
                  <label htmlFor="template_type" className="form-label">Template Type *</label>
                  <select
                    id="template_type"
                    className="form-select"
                    value={formData.template_type}
                    onChange={(e) => setFormData(prev => ({ ...prev, template_type: e.target.value }))}
                    required
                  >
                    <option value="">Select a type</option>
                    {templateTypes.map(type => (
                      <option key={type.value} value={type.value}>
                        {type.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="modal-form-group">
                  <label htmlFor="category" className="form-label">Category</label>
                  <select
                    id="category"
                    className="form-select"
                    value={formData.category}
                    onChange={(e) => setFormData(prev => ({ ...prev, category: e.target.value }))}
                  >
                    <option value="">Select a category</option>
                    {templateCategories.map(category => (
                      <option key={category} value={category}>
                        {category}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="modal-form-group">
                  <label htmlFor="version" className="form-label">Version</label>
                  <input
                    type="text"
                    id="version"
                    className="form-input"
                    value={formData.version}
                    onChange={(e) => setFormData(prev => ({ ...prev, version: e.target.value }))}
                    placeholder="1.0.0"
                  />
                </div>

                <div className="modal-form-group">
                  <label className="form-label">
                    <input
                      type="checkbox"
                      className="form-checkbox mr-2"
                      checked={formData.is_public}
                      onChange={(e) => setFormData(prev => ({ ...prev, is_public: e.target.checked }))}
                    />
                    Public Template
                  </label>
                </div>

                <div className="modal-form-group full-width">
                  <label htmlFor="description" className="form-label">Description</label>
                  <textarea
                    id="description"
                    className="form-input"
                    value={formData.description}
                    onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
                    placeholder="Describe what this template is for and what it includes..."
                    rows="3"
                  />
                </div>
              </div>
            )}

            {activeTab === 'config' && (
              <div className="modal-grid modal-grid-cols-2">
                <div className="modal-form-group">
                  <label htmlFor="icon_url" className="form-label">Icon URL</label>
                  <input
                    type="url"
                    id="icon_url"
                    className="form-input"
                    value={formData.icon_url}
                    onChange={(e) => setFormData(prev => ({ ...prev, icon_url: e.target.value }))}
                    placeholder="https://example.com/icon.png"
                  />
                </div>

                <div className="modal-form-group">
                  <label htmlFor="preview_image_url" className="form-label">Preview Image URL</label>
                  <input
                    type="url"
                    id="preview_image_url"
                    className="form-input"
                    value={formData.preview_image_url}
                    onChange={(e) => setFormData(prev => ({ ...prev, preview_image_url: e.target.value }))}
                    placeholder="https://example.com/preview.png"
                  />
                </div>

                <div className="modal-form-group full-width">
                  <label htmlFor="documentation_url" className="form-label">Documentation URL</label>
                  <input
                    type="url"
                    id="documentation_url"
                    className="form-input"
                    value={formData.documentation_url}
                    onChange={(e) => setFormData(prev => ({ ...prev, documentation_url: e.target.value }))}
                    placeholder="https://docs.example.com/template"
                  />
                </div>

                <div className="modal-form-group full-width">
                  <label htmlFor="features" className="form-label">Features (comma-separated)</label>
                  <textarea
                    id="features"
                    className="form-input"
                    value={formData.features}
                    onChange={(e) => setFormData(prev => ({ ...prev, features: e.target.value }))}
                    placeholder="Real-time chat, AI responses, Custom styling, File uploads"
                    rows="2"
                  />
                </div>
              </div>
            )}

            {activeTab === 'resources' && (
              <div className="modal-grid modal-grid-cols-2">
                <div className="modal-form-group">
                  <label htmlFor="required_resources" className="form-label">Required Resources (comma-separated)</label>
                  <textarea
                    id="required_resources"
                    className="form-input"
                    value={formData.required_resources}
                    onChange={(e) => setFormData(prev => ({ ...prev, required_resources: e.target.value }))}
                    placeholder="database, redis, storage"
                    rows="3"
                  />
                </div>

                <div className="modal-form-group">
                  <label htmlFor="optional_resources" className="form-label">Optional Resources (comma-separated)</label>
                  <textarea
                    id="optional_resources"
                    className="form-input"
                    value={formData.optional_resources}
                    onChange={(e) => setFormData(prev => ({ ...prev, optional_resources: e.target.value }))}
                    placeholder="cdn, analytics, monitoring"
                    rows="3"
                  />
                </div>

                <div className="modal-form-group full-width">
                  <label htmlFor="supported_agent_types" className="form-label">Supported Agent Types (comma-separated)</label>
                  <textarea
                    id="supported_agent_types"
                    className="form-input"
                    value={formData.supported_agent_types}
                    onChange={(e) => setFormData(prev => ({ ...prev, supported_agent_types: e.target.value }))}
                    placeholder="chat_agent, task_agent, analysis_agent"
                    rows="2"
                  />
                </div>
              </div>
            )}

            {activeTab === 'advanced' && (
              <div className="modal-grid modal-grid-cols-2">
                <div className="modal-form-group">
                  <label htmlFor="min_memory_mb" className="form-label">Min Memory (MB)</label>
                  <input
                    type="number"
                    id="min_memory_mb"
                    className="form-input"
                    value={formData.min_memory_mb}
                    onChange={(e) => setFormData(prev => ({ ...prev, min_memory_mb: e.target.value }))}
                    placeholder="512"
                    min="0"
                  />
                </div>

                <div className="modal-form-group">
                  <label htmlFor="max_memory_mb" className="form-label">Max Memory (MB)</label>
                  <input
                    type="number"
                    id="max_memory_mb"
                    className="form-input"
                    value={formData.max_memory_mb}
                    onChange={(e) => setFormData(prev => ({ ...prev, max_memory_mb: e.target.value }))}
                    placeholder="2048"
                    min="0"
                  />
                </div>

                <div className="modal-form-group">
                  <label htmlFor="min_cpu_cores" className="form-label">Min CPU Cores</label>
                  <input
                    type="number"
                    id="min_cpu_cores"
                    className="form-input"
                    value={formData.min_cpu_cores}
                    onChange={(e) => setFormData(prev => ({ ...prev, min_cpu_cores: e.target.value }))}
                    placeholder="1"
                    min="0"
                  />
                </div>

                <div className="modal-form-group">
                  <label htmlFor="max_cpu_cores" className="form-label">Max CPU Cores</label>
                  <input
                    type="number"
                    id="max_cpu_cores"
                    className="form-input"
                    value={formData.max_cpu_cores}
                    onChange={(e) => setFormData(prev => ({ ...prev, max_cpu_cores: e.target.value }))}
                    placeholder="4"
                    min="0"
                  />
                </div>

                <div className="modal-form-group">
                  <label className="form-label">
                    <input
                      type="checkbox"
                      className="form-checkbox mr-2"
                      checked={formData.is_active}
                      onChange={(e) => setFormData(prev => ({ ...prev, is_active: e.target.checked }))}
                    />
                    Active Template
                  </label>
                </div>
              </div>
            )}
          </div>

          <div className="modal-actions">
            <button type="button" className="btn btn-secondary" onClick={onClose} disabled={loading}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? 'Creating...' : 'Create Template'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default CreateTemplateModal;
