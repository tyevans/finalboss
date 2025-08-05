import React, { useState, useEffect } from 'react';
import apiClient from '../../api';
import BackendManagementHeader from './BackendManagementHeader';
import BackendFilters from './BackendFilters';
import BackendGrid from './BackendGrid';
import CreateBackendModal from './CreateBackendModal';
import BackendDetailsModal from './BackendDetailsModal';
import BackendConfigModal from './BackendConfigModal';
import './InferenceBackendManagement.css';

const InferenceBackendManagement = ({ currentOrganization }) => {
  const [backends, setBackends] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedBackend, setSelectedBackend] = useState(null);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [showConfigModal, setShowConfigModal] = useState(false);
  const [configBackend, setConfigBackend] = useState(null);
  const [filterStatus, setFilterStatus] = useState('');
  const [filterType, setFilterType] = useState('');
  const [backendMetrics, setBackendMetrics] = useState({});
  const [backendHealth, setBackendHealth] = useState({});
  const [backendConfigs, setBackendConfigs] = useState({});

  // Backend Types from the API schema
  const backendTypes = [
    'dummy',
    'ollama', 
    'openai',
    'deepseek',
    'gemini',
    'grok',
    'anthropic'
  ];

  const backendStatuses = [
    'inactive',
    'active',
    'error',
    'maintenance'
  ];

  useEffect(() => {
    if (currentOrganization) {
      loadBackends();
    }
  }, [currentOrganization, filterStatus, filterType]);

  const loadBackends = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const filters = {
        organization_id: currentOrganization.id,
        limit: 50
      };
      
      if (filterStatus) filters.status = filterStatus;
      if (filterType) filters.backend_type = filterType;

      const backendsData = await apiClient.inference.getInferenceBackends(filters);
      setBackends(backendsData);

      // Load health and metrics for each backend
      for (const backend of backendsData) {
        try {
          const [health, metrics, config] = await Promise.all([
            // TODO: Implement getBackendHealth in inferenceApi
            Promise.resolve({ status: 'unknown' }), // apiClient.getBackendHealth(backend.id),
            // TODO: Implement getBackendMetrics in inferenceApi  
            Promise.resolve({ requests: 0 }), // apiClient.getBackendMetrics(backend.id),
            apiClient.inference.getBackendConfig(backend.id).catch(() => null)
          ]);
          
          setBackendHealth(prev => ({ ...prev, [backend.id]: health }));
          setBackendMetrics(prev => ({ ...prev, [backend.id]: metrics }));
          if (config) {
            setBackendConfigs(prev => ({ ...prev, [backend.id]: config }));
          }
        } catch (err) {
          console.warn(`Failed to load health/metrics for backend ${backend.id}:`, err);
        }
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateBackend = async (backendData) => {
    try {
      const newBackend = await apiClient.inference.createInferenceBackend({
        ...backendData,
        organization_id: currentOrganization.id
      });
      setBackends(prev => [newBackend, ...prev]);
      setShowCreateForm(false);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleUpdateBackend = async (backendId, backendData) => {
    try {
      const updatedBackend = await apiClient.inference.updateInferenceBackend(backendId, backendData);
      setBackends(prev => prev.map(backend => 
        backend.id === backendId ? updatedBackend : backend
      ));
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDeleteBackend = async (backendId) => {
    if (window.confirm('Are you sure you want to delete this inference backend?')) {
      try {
        await apiClient.inference.deleteInferenceBackend(backendId);
        setBackends(prev => prev.filter(backend => backend.id !== backendId));
        setSelectedBackend(null);
      } catch (err) {
        setError(err.message);
      }
    }
  };

  const handleConfigureBackend = (backend) => {
    setConfigBackend(backend);
    setShowConfigModal(true);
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

  if (!currentOrganization) {
    return (
      <div className="main-content">
        <div className="container">
          <div className="empty-state">
            <div className="empty-state-icon">🧠</div>
            <h3 className="empty-state-title">Select an Organization</h3>
            <p className="empty-state-description">Choose an organization to manage its inference backends.</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="main-content">
      <div className="container">
        <BackendManagementHeader 
          currentOrganization={currentOrganization}
          onCreateBackend={() => setShowCreateForm(true)}
        />

        <BackendFilters
          filterStatus={filterStatus}
          setFilterStatus={setFilterStatus}
          filterType={filterType}
          setFilterType={setFilterType}
          backendStatuses={backendStatuses}
          backendTypes={backendTypes}
          onRefresh={loadBackends}
          loading={loading}
        />

        {error && (
          <div className="error-container">
            <h3 className="error-title">Error Loading Backends</h3>
            <p className="error-message">{error}</p>
            <button 
              onClick={() => {
                setError(null);
                loadBackends();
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
            <p className="loading-text">Loading backends...</p>
          </div>
        ) : (
          <BackendGrid
            backends={backends}
            backendHealth={backendHealth}
            backendMetrics={backendMetrics}
            onUpdate={handleUpdateBackend}
            onDelete={handleDeleteBackend}
            onBackendClick={setSelectedBackend}
            onConfigure={handleConfigureBackend}
            onCreateFirst={() => setShowCreateForm(true)}
          />
        )}

        {/* Create Backend Modal */}
        {showCreateForm && (
          <CreateBackendModal
            onClose={() => setShowCreateForm(false)}
            onCreate={handleCreateBackend}
            backendTypes={backendTypes}
            currentOrganization={currentOrganization}
          />
        )}

        {/* Backend Details Modal */}
        {selectedBackend && (
          <BackendDetailsModal
            backend={selectedBackend}
            health={backendHealth[selectedBackend.id]}
            metrics={backendMetrics[selectedBackend.id]}
            onClose={() => setSelectedBackend(null)}
            onUpdate={handleUpdateBackend}
            onDelete={handleDeleteBackend}
          />
        )}

        {/* Backend Configuration Modal */}
        {showConfigModal && configBackend && (
          <BackendConfigModal
            backend={configBackend}
            onClose={() => {
              setShowConfigModal(false);
              setConfigBackend(null);
            }}
            onConfigUpdated={() => {
              setShowConfigModal(false);
              setConfigBackend(null);
              loadBackends(); // Refresh backends after config update
            }}
          />
        )}
      </div>
    </div>
  );
};

export default InferenceBackendManagement;
