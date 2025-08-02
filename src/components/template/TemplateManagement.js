import React, { useState, useEffect } from 'react';
import { apiClient } from '../../apiClient';
import TemplateManagementHeader from './TemplateManagementHeader';
import TemplateFilters from './TemplateFilters';
import TemplateGrid from './TemplateGrid';
import CreateTemplateModal from './CreateTemplateModal';
import TemplateDetailsModal from './TemplateDetailsModal';
import './TemplateManagement.css';

const TemplateManagement = ({ currentUser }) => {
  const [templates, setTemplates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedTemplate, setSelectedTemplate] = useState(null);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [filterType, setFilterType] = useState('');
  const [filterCategory, setFilterCategory] = useState('');
  const [filterPublic, setFilterPublic] = useState('');
  const [templateUsage, setTemplateUsage] = useState({});
  const [templateTypes, setTemplateTypes] = useState([]);

  // Template categories (can be fetched from API or defined here)
  const templateCategories = [
    'AI & Machine Learning',
    'Web Development',
    'Data Processing',
    'Game Development',
    'Automation',
    'Communication',
    'Analytics',
    'Other'
  ];

  useEffect(() => {
    loadTemplates();
    loadTemplateTypes();
  }, [filterType, filterCategory, filterPublic]);

  const loadTemplates = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const filters = {
        limit: 50
      };
      
      if (filterType) filters.template_type = filterType;
      if (filterCategory) filters.category = filterCategory;
      if (filterPublic !== '') filters.is_public = filterPublic === 'true';

      const templatesData = await apiClient.getProjectTemplates(filters);
      const templatesArray = Array.isArray(templatesData) ? templatesData : [];
      
      // Ensure all templates have required fields with fallbacks
      const normalizedTemplates = templatesArray.map(template => ({
        ...template,
        template_type: template.template_type || 'custom',
        name: template.name || 'Untitled Template',
        version: template.version || '1.0.0',
        is_active: template.is_active !== undefined ? template.is_active : true,
        is_public: template.is_public !== undefined ? template.is_public : false
      }));
      
      setTemplates(normalizedTemplates);

      // Load usage statistics for each template
      for (const template of normalizedTemplates) {
        try {
          const usage = await apiClient.getTemplateUsage(template.id);
          setTemplateUsage(prev => ({ ...prev, [template.id]: usage }));
        } catch (err) {
          console.warn(`Failed to load usage for template ${template.id}:`, err);
        }
      }
    } catch (err) {
      console.error('Failed to load templates:', err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const loadTemplateTypes = async () => {
    try {
      const typesData = await apiClient.getTemplateTypes();
      setTemplateTypes(typesData.types || []);
    } catch (err) {
      console.warn('Failed to load template types:', err);
    }
  };

  const handleCreateTemplate = async (templateData) => {
    try {
      console.log('Current user:', currentUser);
      console.log('User roles:', currentUser?.roles);
      console.log('Creating template with data:', templateData);
      
      const newTemplate = await apiClient.createProjectTemplate(templateData);
      console.log('Created template:', newTemplate);
      
      // Normalize the new template data
      const normalizedTemplate = {
        ...newTemplate,
        template_type: newTemplate.template_type || 'custom',
        name: newTemplate.name || 'Untitled Template',
        version: newTemplate.version || '1.0.0',
        is_active: newTemplate.is_active !== undefined ? newTemplate.is_active : true,
        is_public: newTemplate.is_public !== undefined ? newTemplate.is_public : false
      };
      
      setTemplates(prev => [normalizedTemplate, ...prev]);
      setShowCreateForm(false);
    } catch (err) {
      console.error('Failed to create template:', err);
      setError(`Failed to create template: ${err.message}`);
      throw err; // Re-throw so the modal can handle it
    }
  };

  const handleUpdateTemplate = async (templateId, updateData) => {
    try {
      const updatedTemplate = await apiClient.updateProjectTemplate(templateId, updateData);
      
      // Normalize the updated template data
      const normalizedTemplate = {
        ...updatedTemplate,
        template_type: updatedTemplate.template_type || 'custom',
        name: updatedTemplate.name || 'Untitled Template',
        version: updatedTemplate.version || '1.0.0',
        is_active: updatedTemplate.is_active !== undefined ? updatedTemplate.is_active : true,
        is_public: updatedTemplate.is_public !== undefined ? updatedTemplate.is_public : false
      };
      
      setTemplates(prev => prev.map(template => 
        template.id === templateId ? normalizedTemplate : template
      ));
      if (selectedTemplate && selectedTemplate.id === templateId) {
        setSelectedTemplate(normalizedTemplate);
      }
    } catch (err) {
      console.error('Failed to update template:', err);
      setError(err.message);
    }
  };

  const handleDeleteTemplate = async (templateId) => {
    if (window.confirm('Are you sure you want to delete this template? This action cannot be undone.')) {
      try {
        await apiClient.deleteProjectTemplate(templateId);
        setTemplates(prev => prev.filter(template => template.id !== templateId));
        setSelectedTemplate(null);
      } catch (err) {
        console.error('Failed to delete template:', err);
        setError(err.message);
      }
    }
  };

  const handleToggleActive = async (templateId, isActive) => {
    try {
      await handleUpdateTemplate(templateId, { is_active: isActive });
    } catch (err) {
      console.error('Failed to toggle template status:', err);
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
        <TemplateManagementHeader 
          onCreateTemplate={() => setShowCreateForm(true)}
        />

        <TemplateFilters
          filterType={filterType}
          setFilterType={setFilterType}
          filterCategory={filterCategory}
          setFilterCategory={setFilterCategory}
          filterPublic={filterPublic}
          setFilterPublic={setFilterPublic}
          templateTypes={templateTypes}
          templateCategories={templateCategories}
          onRefresh={loadTemplates}
          loading={loading}
        />

        {error && (
          <div className="error-container">
            <h3 className="error-title">Error Loading Templates</h3>
            <p className="error-message">{error}</p>
            <button 
              onClick={() => {
                setError(null);
                loadTemplates();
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
            <p className="loading-text">Loading templates...</p>
          </div>
        ) : (
          <TemplateGrid
            templates={templates}
            templateUsage={templateUsage}
            onTemplateClick={setSelectedTemplate}
            onToggleActive={handleToggleActive}
            onDelete={handleDeleteTemplate}
            onCreateFirst={() => setShowCreateForm(true)}
            currentUser={currentUser}
          />
        )}

        {/* Create Template Modal */}
        {showCreateForm && (
          <CreateTemplateModal
            onClose={() => setShowCreateForm(false)}
            onCreate={handleCreateTemplate}
            templateTypes={templateTypes}
            templateCategories={templateCategories}
            currentUser={currentUser}
          />
        )}

        {/* Template Details Modal */}
        {selectedTemplate && (
          <TemplateDetailsModal
            template={selectedTemplate}
            usage={templateUsage[selectedTemplate.id]}
            onClose={() => setSelectedTemplate(null)}
            onUpdate={handleUpdateTemplate}
            onDelete={handleDeleteTemplate}
            onToggleActive={handleToggleActive}
            formatDate={formatDate}
          />
        )}
      </div>
    </div>
  );
};

export default TemplateManagement;
