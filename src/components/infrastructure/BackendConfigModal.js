import React, { useState, useEffect } from 'react';
import apiClient from '../../api';

const BackendConfigModal = ({ backend, onClose, onConfigUpdated }) => {
  const [config, setConfig] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [saving, setSaving] = useState(false);

  // Load configuration on mount
  useEffect(() => {
    loadConfig();
  }, [backend]);

  const loadConfig = async () => {
    try {
      setLoading(true);
      setError(null);
      const configData = await apiClient.inference.getBackendConfig(backend.id);
      setConfig(configData || getDefaultConfig(backend.backend_type));
    } catch (err) {
      console.warn('No config found, using defaults:', err);
      setConfig(getDefaultConfig(backend.backend_type));
    } finally {
      setLoading(false);
    }
  };

  const getDefaultConfig = (backendType) => {
    const defaults = {
      dummy: {
        response_delay_ms: 1000,
        failure_rate: 0.0,
        custom_responses: []
      },
      ollama: {
        base_url: 'http://localhost:11434',
        model_name: 'llama2',
        temperature: '0.7',
        top_p: '1.0',
        top_k: '40',
        repeat_penalty: '1.1',
        stop_sequences: [],
        stream: false,
        num_predict: 2048,
        num_ctx: 4096
      },
      openai: {
        api_key: '',
        base_url: 'https://api.openai.com/v1',
        model_name: 'gpt-4o-mini',
        temperature: '0.7',
        max_tokens: 4096,
        top_p: '1.0',
        frequency_penalty: '0.0',
        presence_penalty: '0.0',
        use_functions: false,
        use_tools: false,
        response_format: 'text',
        organization_id: ''
      },
      deepseek: {
        api_key: '',
        base_url: 'https://api.deepseek.com',
        model_name: 'deepseek-chat',
        temperature: '0.7',
        max_tokens: null,
        top_p: '1.0',
        frequency_penalty: '0.0',
        presence_penalty: '0.0',
        stream: false,
        stop_sequences: [],
        requests_per_minute: 60,
        tokens_per_minute: 30000
      },
      gemini: {
        api_key: '',
        base_url: 'https://generativelanguage.googleapis.com',
        model_name: 'gemini-pro',
        temperature: '0.7',
        max_output_tokens: null,
        top_p: '1.0',
        top_k: 1,
        candidate_count: 1,
        stop_sequences: [],
        harm_category_harassment: 'BLOCK_MEDIUM_AND_ABOVE',
        harm_category_hate_speech: 'BLOCK_MEDIUM_AND_ABOVE',
        harm_category_sexually_explicit: 'BLOCK_MEDIUM_AND_ABOVE',
        harm_category_dangerous_content: 'BLOCK_MEDIUM_AND_ABOVE',
        requests_per_minute: 60
      },
      grok: {
        api_key: '',
        base_url: 'https://api.x.ai',
        model_name: 'grok-1',
        temperature: '0.7',
        max_tokens: null,
        top_p: '1.0',
        stream: false,
        stop_sequences: [],
        system_prompt: '',
        requests_per_minute: 60,
        tokens_per_minute: 50000
      },
      anthropic: {
        api_key: '',
        base_url: 'https://api.anthropic.com',
        model_name: 'claude-3-sonnet-20240229',
        temperature: '0.7',
        max_tokens: 1024,
        top_p: '1.0',
        top_k: 5,
        system_prompt: '',
        stop_sequences: [],
        stream: false,
        anthropic_version: '2023-06-01',
        requests_per_minute: 1000,
        tokens_per_minute: 80000
      }
    };
    return defaults[backendType] || {};
  };

  const handleSave = async (e) => {
    e.preventDefault();
    try {
      setSaving(true);
      setError(null);
      
      try {
        // Try to update existing configuration
        await apiClient.inference.updateBackendConfig(backend.id, config);
      } catch (updateError) {
        // If update fails with 404, create new configuration
        if (updateError.status === 404 || 
            updateError.message.includes('404') || 
            updateError.message.includes('not found') ||
            updateError.message.includes('Configuration not found')) {
          await apiClient.inference.createBackendConfig(backend.id, config);
        } else {
          throw updateError;
        }
      }
      
      onConfigUpdated();
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const updateConfig = (key, value) => {
    setConfig(prev => ({ ...prev, [key]: value }));
  };

  const renderFormField = (key, value, type = 'text', options = {}) => {
    const {
      label = key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
      placeholder = '',
      required = false,
      min,
      max,
      step,
      help,
      isPassword = key.includes('key') || key.includes('password'),
      isTextarea = key.includes('prompt') || key.includes('system'),
      selectOptions = null
    } = options;

    if (selectOptions) {
      return (
        <div key={key} className="modal-form-group">
          <label className="form-label">{label}</label>
          <select
            className="form-select"
            value={value || ''}
            onChange={(e) => updateConfig(key, e.target.value)}
          >
            {selectOptions.map(option => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
          {help && <div className="form-field-help">{help}</div>}
        </div>
      );
    }

    if (type === 'boolean') {
      return (
        <div key={key} className="modal-form-group">
          <label className="form-label">
            <input
              type="checkbox"
              className="form-checkbox mr-2"
              checked={value || false}
              onChange={(e) => updateConfig(key, e.target.checked)}
            />
            {label}
          </label>
          {help && <div className="form-field-help">{help}</div>}
        </div>
      );
    }

    if (isTextarea) {
      return (
        <div key={key} className="modal-form-group">
          <label className="form-label">{label}</label>
          <textarea
            className={`form-input ${help ? 'has-help' : ''}`}
            value={value || ''}
            onChange={(e) => updateConfig(key, e.target.value)}
            placeholder={placeholder}
            rows="3"
          />
          {help && <div className="form-field-help">{help}</div>}
        </div>
      );
    }

    return (
      <div key={key} className="modal-form-group">
        <label className="form-label">{label}</label>
        <input
          type={isPassword ? 'password' : type}
          className={`form-input ${help ? 'has-help' : ''}`}
          value={value || ''}
          onChange={(e) => {
            const val = type === 'number' ? (e.target.value === '' ? null : parseFloat(e.target.value)) : e.target.value;
            updateConfig(key, val);
          }}
          placeholder={placeholder}
          required={required}
          min={min}
          max={max}
          step={step}
        />
        {help && <div className="form-field-help">{help}</div>}
      </div>
    );
  };

  const renderConfigForm = () => {
    if (!config) return null;

    switch (backend.backend_type) {
      case 'dummy':
        return (
          <div className="modal-grid modal-grid-cols-2">
            {renderFormField('response_delay_ms', config.response_delay_ms, 'number', {
              label: 'Response Delay (ms)',
              min: 0,
              max: 10000
            })}
            {renderFormField('failure_rate', config.failure_rate, 'number', {
              label: 'Failure Rate (0.0-1.0)',
              min: 0,
              max: 1,
              step: 0.1
            })}
          </div>
        );

      case 'ollama':
        return (
          <div className="modal-grid modal-grid-cols-2">
            {renderFormField('base_url', config.base_url, 'url', {
              label: 'Base URL',
              required: true,
              placeholder: 'http://localhost:11434'
            })}
            {renderFormField('model_name', config.model_name, 'text', {
              label: 'Model Name',
              required: true,
              placeholder: 'llama2'
            })}
            {renderFormField('temperature', config.temperature, 'text', {
              label: 'Temperature',
              placeholder: '0.7'
            })}
            {renderFormField('top_p', config.top_p, 'text', {
              label: 'Top P',
              placeholder: '1.0'
            })}
            {renderFormField('top_k', config.top_k, 'text', {
              label: 'Top K',
              placeholder: '40'
            })}
            {renderFormField('repeat_penalty', config.repeat_penalty, 'text', {
              label: 'Repeat Penalty',
              placeholder: '1.1'
            })}
            {renderFormField('num_predict', config.num_predict, 'number', {
              label: 'Number of Tokens to Predict',
              min: 1,
              max: 8192
            })}
            {renderFormField('num_ctx', config.num_ctx, 'number', {
              label: 'Context Window Size',
              min: 1,
              max: 32768
            })}
            {renderFormField('stream', config.stream, 'boolean')}
          </div>
        );

      case 'openai':
        return (
          <div className="modal-grid modal-grid-cols-2">
            {/* API Configuration */}
            <div className="modal-form-section" style={{ gridColumn: '1 / -1' }}>
              <h4>API Configuration</h4>
            </div>
            {renderFormField('api_key', config.api_key, 'password', {
              label: 'API Key',
              required: true,
              placeholder: 'sk-...',
              help: 'Your OpenAI API key from platform.openai.com'
            })}
            {renderFormField('organization_id', config.organization_id, 'text', {
              label: 'Organization ID (Optional)',
              placeholder: 'org-...',
              help: 'Optional organization ID for team accounts'
            })}
            {renderFormField('base_url', config.base_url, 'url', {
              label: 'Base URL',
              placeholder: 'https://api.openai.com/v1',
              help: 'Custom base URL for OpenAI-compatible APIs'
            })}
            
            {/* Model Configuration */}
            <div className="modal-form-section" style={{ gridColumn: '1 / -1', marginTop: '1.5rem' }}>
              <h4>Model Configuration</h4>
            </div>
            {renderFormField('model_name', config.model_name, 'text', {
              label: 'Model Name',
              required: true,
              selectOptions: [
                // GPT-4o models (current flagship)
                { value: 'gpt-4o', label: 'GPT-4o (Latest)' },
                { value: 'gpt-4o-mini', label: 'GPT-4o Mini (Fast & Cost-effective)' },
                
                // GPT-4 models  
                { value: 'gpt-4-turbo', label: 'GPT-4 Turbo' },
                { value: 'gpt-4', label: 'GPT-4' },
                
                // GPT-3.5 models (legacy but still available)
                { value: 'gpt-3.5-turbo', label: 'GPT-3.5 Turbo (Legacy)' },
                
                // Reasoning models
                { value: 'o1-preview', label: 'o1 Preview (Reasoning)' },
                { value: 'o1-mini', label: 'o1 Mini (Reasoning)' },
                
                // Custom/other models
                { value: 'custom', label: 'Custom Model' }
              ]
            })}
            
            {/* Generation Parameters */}
            <div className="modal-form-section" style={{ gridColumn: '1 / -1', marginTop: '1.5rem' }}>
              <h4>Generation Parameters</h4>
            </div>
            {renderFormField('temperature', config.temperature, 'number', {
              label: 'Temperature',
              placeholder: '0.7',
              min: 0,
              max: 2,
              step: 0.1,
              help: 'Controls randomness (0 = deterministic, 2 = very random)'
            })}
            {renderFormField('max_tokens', config.max_tokens, 'number', {
              label: 'Max Tokens',
              min: 1,
              max: 128000,
              help: 'Maximum tokens in the response'
            })}
            {renderFormField('top_p', config.top_p, 'number', {
              label: 'Top P',
              placeholder: '1.0',
              min: 0,
              max: 1,
              step: 0.01,
              help: 'Nucleus sampling threshold'
            })}
            {renderFormField('frequency_penalty', config.frequency_penalty, 'number', {
              label: 'Frequency Penalty',
              placeholder: '0.0',
              min: -2,
              max: 2,
              step: 0.1,
              help: 'Reduces repetition of tokens based on frequency'
            })}
            {renderFormField('presence_penalty', config.presence_penalty, 'number', {
              label: 'Presence Penalty',
              placeholder: '0.0',
              min: -2,
              max: 2,
              step: 0.1,
              help: 'Reduces repetition of tokens based on presence'
            })}
            
            {/* Advanced Features */}
            <div className="modal-form-section" style={{ gridColumn: '1 / -1', marginTop: '1.5rem' }}>
              <h4>Advanced Features</h4>
            </div>
            {renderFormField('use_functions', config.use_functions, 'boolean', {
              label: 'Enable Function Calling',
              help: 'Allow the model to call predefined functions'
            })}
            {renderFormField('use_tools', config.use_tools, 'boolean', {
              label: 'Enable Tool Usage',
              help: 'Allow the model to use available tools'
            })}
            {renderFormField('response_format', config.response_format, 'text', {
              label: 'Response Format',
              selectOptions: [
                { value: 'text', label: 'Text (Default)' },
                { value: 'json_object', label: 'JSON Object' }
              ],
              help: 'Expected format of the model response'
            })}
          </div>
        );

      case 'deepseek':
        return (
          <div className="modal-grid modal-grid-cols-2">
            {renderFormField('api_key', config.api_key, 'password', {
              label: 'API Key',
              required: true,
              placeholder: 'sk-...'
            })}
            {renderFormField('base_url', config.base_url, 'url', {
              label: 'Base URL',
              placeholder: 'https://api.deepseek.com'
            })}
            {renderFormField('model_name', config.model_name, 'text', {
              label: 'Model Name',
              required: true,
              selectOptions: [
                { value: 'deepseek-chat', label: 'DeepSeek Chat' },
                { value: 'deepseek-coder', label: 'DeepSeek Coder' }
              ]
            })}
            {renderFormField('temperature', config.temperature, 'text', {
              label: 'Temperature',
              placeholder: '0.7'
            })}
            {renderFormField('max_tokens', config.max_tokens, 'number', {
              label: 'Max Tokens',
              min: 1,
              max: 32768
            })}
            {renderFormField('top_p', config.top_p, 'text', {
              label: 'Top P',
              placeholder: '1.0'
            })}
            {renderFormField('frequency_penalty', config.frequency_penalty, 'text', {
              label: 'Frequency Penalty',
              placeholder: '0.0'
            })}
            {renderFormField('presence_penalty', config.presence_penalty, 'text', {
              label: 'Presence Penalty',
              placeholder: '0.0'
            })}
            {renderFormField('requests_per_minute', config.requests_per_minute, 'number', {
              label: 'Requests Per Minute',
              min: 1,
              max: 1000
            })}
            {renderFormField('tokens_per_minute', config.tokens_per_minute, 'number', {
              label: 'Tokens Per Minute',
              min: 1,
              max: 100000
            })}
            {renderFormField('stream', config.stream, 'boolean')}
          </div>
        );

      case 'gemini':
        return (
          <div className="modal-grid modal-grid-cols-2">
            {renderFormField('api_key', config.api_key, 'password', {
              label: 'API Key',
              required: true,
              placeholder: 'AIza...'
            })}
            {renderFormField('base_url', config.base_url, 'url', {
              label: 'Base URL',
              placeholder: 'https://generativelanguage.googleapis.com'
            })}
            {renderFormField('model_name', config.model_name, 'text', {
              label: 'Model Name',
              required: true,
              selectOptions: [
                { value: 'gemini-pro', label: 'Gemini Pro' },
                { value: 'gemini-pro-vision', label: 'Gemini Pro Vision' }
              ]
            })}
            {renderFormField('temperature', config.temperature, 'text', {
              label: 'Temperature',
              placeholder: '0.7'
            })}
            {renderFormField('max_output_tokens', config.max_output_tokens, 'number', {
              label: 'Max Output Tokens',
              min: 1,
              max: 8192
            })}
            {renderFormField('top_p', config.top_p, 'text', {
              label: 'Top P',
              placeholder: '1.0'
            })}
            {renderFormField('top_k', config.top_k, 'number', {
              label: 'Top K',
              min: 1,
              max: 100
            })}
            {renderFormField('candidate_count', config.candidate_count, 'number', {
              label: 'Candidate Count',
              min: 1,
              max: 8
            })}
            {renderFormField('harm_category_harassment', config.harm_category_harassment, 'text', {
              label: 'Harassment Filter',
              selectOptions: [
                { value: 'BLOCK_NONE', label: 'Block None' },
                { value: 'BLOCK_ONLY_HIGH', label: 'Block Only High' },
                { value: 'BLOCK_MEDIUM_AND_ABOVE', label: 'Block Medium and Above' },
                { value: 'BLOCK_LOW_AND_ABOVE', label: 'Block Low and Above' }
              ]
            })}
            {renderFormField('harm_category_hate_speech', config.harm_category_hate_speech, 'text', {
              label: 'Hate Speech Filter',
              selectOptions: [
                { value: 'BLOCK_NONE', label: 'Block None' },
                { value: 'BLOCK_ONLY_HIGH', label: 'Block Only High' },
                { value: 'BLOCK_MEDIUM_AND_ABOVE', label: 'Block Medium and Above' },
                { value: 'BLOCK_LOW_AND_ABOVE', label: 'Block Low and Above' }
              ]
            })}
            {renderFormField('requests_per_minute', config.requests_per_minute, 'number', {
              label: 'Requests Per Minute',
              min: 1,
              max: 1000
            })}
          </div>
        );

      case 'grok':
        return (
          <div className="modal-grid modal-grid-cols-2">
            {renderFormField('api_key', config.api_key, 'password', {
              label: 'API Key',
              required: true,
              placeholder: 'xai-...'
            })}
            {renderFormField('base_url', config.base_url, 'url', {
              label: 'Base URL',
              placeholder: 'https://api.x.ai'
            })}
            {renderFormField('model_name', config.model_name, 'text', {
              label: 'Model Name',
              required: true,
              selectOptions: [
                { value: 'grok-1', label: 'Grok-1' },
                { value: 'grok-2', label: 'Grok-2' }
              ]
            })}
            {renderFormField('temperature', config.temperature, 'text', {
              label: 'Temperature',
              placeholder: '0.7'
            })}
            {renderFormField('max_tokens', config.max_tokens, 'number', {
              label: 'Max Tokens',
              min: 1,
              max: 32768
            })}
            {renderFormField('top_p', config.top_p, 'text', {
              label: 'Top P',
              placeholder: '1.0'
            })}
            {renderFormField('system_prompt', config.system_prompt, 'text', {
              label: 'System Prompt',
              placeholder: 'You are a helpful assistant...'
            })}
            {renderFormField('requests_per_minute', config.requests_per_minute, 'number', {
              label: 'Requests Per Minute',
              min: 1,
              max: 1000
            })}
            {renderFormField('tokens_per_minute', config.tokens_per_minute, 'number', {
              label: 'Tokens Per Minute',
              min: 1,
              max: 100000
            })}
            {renderFormField('stream', config.stream, 'boolean')}
          </div>
        );

      case 'anthropic':
        return (
          <div className="modal-grid modal-grid-cols-2">
            {renderFormField('api_key', config.api_key, 'password', {
              label: 'API Key',
              required: true,
              placeholder: 'sk-ant-...'
            })}
            {renderFormField('base_url', config.base_url, 'url', {
              label: 'Base URL',
              placeholder: 'https://api.anthropic.com'
            })}
            {renderFormField('model_name', config.model_name, 'text', {
              label: 'Model Name',
              required: true,
              selectOptions: [
                { value: 'claude-3-opus-20240229', label: 'Claude 3 Opus' },
                { value: 'claude-3-sonnet-20240229', label: 'Claude 3 Sonnet' },
                { value: 'claude-3-haiku-20240307', label: 'Claude 3 Haiku' },
                { value: 'claude-2.1', label: 'Claude 2.1' },
                { value: 'claude-2.0', label: 'Claude 2.0' }
              ]
            })}
            {renderFormField('anthropic_version', config.anthropic_version, 'text', {
              label: 'Anthropic Version',
              placeholder: '2023-06-01'
            })}
            {renderFormField('temperature', config.temperature, 'text', {
              label: 'Temperature',
              placeholder: '0.7'
            })}
            {renderFormField('max_tokens', config.max_tokens, 'number', {
              label: 'Max Tokens',
              required: true,
              min: 1,
              max: 200000
            })}
            {renderFormField('top_p', config.top_p, 'text', {
              label: 'Top P',
              placeholder: '1.0'
            })}
            {renderFormField('top_k', config.top_k, 'number', {
              label: 'Top K',
              min: 1,
              max: 100
            })}
            {renderFormField('system_prompt', config.system_prompt, 'text', {
              label: 'System Prompt',
              placeholder: 'You are a helpful assistant...'
            })}
            {renderFormField('requests_per_minute', config.requests_per_minute, 'number', {
              label: 'Requests Per Minute',
              min: 1,
              max: 10000
            })}
            {renderFormField('tokens_per_minute', config.tokens_per_minute, 'number', {
              label: 'Tokens Per Minute',
              min: 1,
              max: 1000000
            })}
            {renderFormField('stream', config.stream, 'boolean')}
          </div>
        );

      default:
        return (
          <div className="empty-state">
            <p>No configuration options available for {backend.backend_type} backends.</p>
          </div>
        );
    }
  };

  if (loading) {
    return (
      <div className="modal-overlay" onClick={onClose}>
        <div className="modal-content modal-lg" onClick={(e) => e.stopPropagation()}>
          <div className="modal-header">
            <h2>Configure {backend.name}</h2>
            <button className="modal-close-btn" onClick={onClose}>✕</button>
          </div>
          <div className="modal-body">
            <div className="loading-container">
              <div className="loading-spinner"></div>
              <p className="loading-text">Loading configuration...</p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content modal-xl" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h2>Configure {backend.name}</h2>
            <p className="modal-subtitle">
              Backend Type: {backend.backend_type} • Status: {backend.status}
            </p>
          </div>
          <button className="modal-close-btn" onClick={onClose}>✕</button>
        </div>
        
        <form onSubmit={handleSave}>
          <div className="modal-body">
            {error && (
              <div className="error-container" style={{ marginBottom: '1rem' }}>
                <p className="error-message">{error}</p>
              </div>
            )}

            {renderConfigForm()}
          </div>

          <div className="modal-actions">
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button 
              type="submit" 
              className="btn btn-primary"
              disabled={saving}
            >
              {saving ? 'Saving...' : 'Save Configuration'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default BackendConfigModal;
