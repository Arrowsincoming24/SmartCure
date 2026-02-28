/**
 * PrecastIQ Dashboard Application
 * Enhanced with chart visualizations, city presets, and full CRUD
 */

// ===================== Configuration =====================
const API_BASE = '/api';

// City presets - loaded from backend
let CITY_PRESETS = {};

// Chart instances
let strengthCurveChart = null;
let shapImportanceChart = null;

// Weather data cache
let lastWeatherData = null;

// ===================== Initialization =====================
document.addEventListener('DOMContentLoaded', () => {
    // Setup navigation
    setupNavigation();
    
    // Load initial data
    loadMixDesigns();
    loadProjects();
    loadCityPresets();
    loadModelInsights();
    updateStats();
});

// ===================== Navigation =====================
function setupNavigation() {
    const menuLinks = document.querySelectorAll('.sidebar-menu a');
    menuLinks.forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const sectionId = link.dataset.section;
            
            // Update active states
            menuLinks.forEach(l => l.classList.remove('active'));
            link.classList.add('active');
            
            // Show selected section
            document.querySelectorAll('.section').forEach(s => s.classList.add('hidden'));
            document.getElementById(sectionId)?.classList.remove('hidden');
        });
    });
}

// ===================== Toast Notifications =====================
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const icons = { success: '✓', error: '✕', warning: '⚠', info: 'ℹ' };
    
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <span class="toast-icon">${icons[type] || icons.info}</span>
        <span class="toast-message">${message}</span>
        <button class="toast-close" onclick="this.parentElement.remove()">×</button>
    `;
    container.appendChild(toast);
    
    setTimeout(() => toast.remove(), 4000);
}

// ===================== API Helpers =====================
async function apiCall(endpoint, method = 'GET', body = null) {
    const options = {
        method,
        headers: { 'Content-Type': 'application/json' },
    };
    if (body) options.body = JSON.stringify(body);
    
    try {
        const response = await fetch(`${API_BASE}${endpoint}`, options);
        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || 'API Error');
        }
        return await response.json();
    } catch (error) {
        console.error('API Error:', error);
        showToast(error.message, 'error');
        throw error;
    }
}

// ===================== City Presets =====================
async function loadCityPresets() {
    try {
        CITY_PRESETS = await apiCall('/city-presets');
        renderCityButtons();
    } catch (e) {
        console.error('Failed to load city presets:', e);
    }
}

function renderCityButtons() {
    const container = document.getElementById('city-buttons');
    if (!container) return;
    
    container.innerHTML = '';
    Object.entries(CITY_PRESETS).forEach(([city, data]) => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'city-btn';
        btn.textContent = city.charAt(0).toUpperCase() + city.slice(1);
        btn.title = `${data.region} - ${data.ambient_temp_c}°C, ${data.humidity_pct}% humidity`;
        btn.onclick = () => applyCityPreset(city, data);
        container.appendChild(btn);
    });
}

function applyCityPreset(city, data) {
    document.getElementById('opt-region').value = data.region;
    document.getElementById('opt-ambient').value = data.ambient_temp_c;
    document.getElementById('opt-humidity').value = data.humidity_pct;
    document.getElementById('opt-rainfall').value = data.rainfall_mm;
    
    // Highlight selected city
    document.querySelectorAll('.city-btn').forEach(btn => btn.classList.remove('active'));
    event.target.classList.add('active');
    
    showToast(`Applied ${city} climate preset`, 'success');
}

// ===================== Optimization =====================
async function runOptimization(e) {
    e.preventDefault();
    
    const requestBody = {
        mix: {
            cement: parseFloat(document.getElementById('opt-cement').value),
            water: parseFloat(document.getElementById('opt-water').value),
            coarse_aggregate: parseFloat(document.getElementById('opt-coarse').value),
            fine_aggregate: parseFloat(document.getElementById('opt-fine').value),
            blast_furnace_slag: parseFloat(document.getElementById('opt-slag').value),
            fly_ash: parseFloat(document.getElementById('opt-flyash').value),
            superplasticizer: parseFloat(document.getElementById('opt-sp').value),
        },
        target_strength_mpa: parseFloat(document.getElementById('opt-target').value),
        num_moulds: parseInt(document.getElementById('opt-moulds').value),
        element_type: document.getElementById('opt-element').value,
        project_type: document.getElementById('opt-project').value,
        region: document.getElementById('opt-region').value,
        ambient_temp_c: parseFloat(document.getElementById('opt-ambient').value),
        relative_humidity_pct: parseFloat(document.getElementById('opt-humidity').value),
        rainfall_mm_day: parseFloat(document.getElementById('opt-rainfall').value),
        temps_c: [15, 20, 25, 30, 35, 40, 50, 60],
        curing_methods: [0, 1, 2, 3],
        automation_levels: [0, 1, 2, 3],
        top_k: 5,
        cost_by_method: {
            "0": { mould_cost_per_day: 3000, energy_cost_per_mould_day: 50, labor_cost_per_cycle: 400, reset_time_hours: 3 },
            "1": { mould_cost_per_day: 3500, energy_cost_per_mould_day: 0, labor_cost_per_cycle: 500, reset_time_hours: 4 },
            "2": { mould_cost_per_day: 4000, energy_cost_per_mould_day: 100, labor_cost_per_cycle: 450, reset_time_hours: 3.5 },
            "3": { mould_cost_per_day: 5000, energy_cost_per_mould_day: 200, labor_cost_per_cycle: 350, reset_time_hours: 2 }
        }
    };

    try {
        showToast('Running optimization...', 'info');
        const result = await apiCall('/optimize', 'POST', requestBody);
        displayOptimizationResults(result);
        showToast('Optimization complete!', 'success');
    } catch (error) {
        console.error('Optimization failed:', error);
    }
}

function displayOptimizationResults(result) {
    const container = document.getElementById('optimization-results');
    container.classList.remove('hidden');
    
    // Warnings
    const warningsBox = document.getElementById('opt-warnings');
    if (result.warnings && result.warnings.length > 0) {
        warningsBox.innerHTML = result.warnings.map(w => `<p>⚠️ ${w}</p>`).join('');
        warningsBox.classList.remove('hidden');
    } else {
        warningsBox.classList.add('hidden');
    }
    
    // Strategies
    const strategiesGrid = document.getElementById('opt-strategies');
    if (result.recommendations && result.recommendations.length > 0) {
        strategiesGrid.innerHTML = result.recommendations.map((s, i) => `
            <div class="strategy-card ${i === 0 ? 'best' : ''}">
                <div class="strategy-header">
                    <span class="strategy-rank">${i === 0 ? '🏆 Best' : `#${i + 1}`}</span>
                    <span class="strategy-method">${s.curing_method_name}</span>
                </div>
                <div class="strategy-metrics">
                    <div class="metric">
                        <span class="metric-label">Cycle Time</span>
                        <span class="metric-value">${s.cycle_time_days.toFixed(2)} days</span>
                    </div>
                    <div class="metric">
                        <span class="metric-label">Total Cost</span>
                        <span class="metric-value">₹${s.total_cost_inr.toLocaleString()}</span>
                    </div>
                    <div class="metric">
                        <span class="metric-label">Strength Achieved</span>
                        <span class="metric-value">${s.strength_achieved_mpa.toFixed(1)} MPa</span>
                    </div>
                    <div class="metric">
                        <span class="metric-label">Elements/Week</span>
                        <span class="metric-value">${s.elements_per_week}</span>
                    </div>
                    <div class="metric">
                        <span class="metric-label">Curing Temp</span>
                        <span class="metric-value">${s.curing_temp_c}°C</span>
                    </div>
                    <div class="metric">
                        <span class="metric-label">Automation</span>
                        <span class="metric-value">Level ${s.automation_level}</span>
                    </div>
                </div>
                <div class="strategy-details">
                    <small>Demould: ${s.demould_time_days.toFixed(2)}d | Climate Delay: ${s.climate_delay_days.toFixed(3)}d</small>
                </div>
            </div>
        `).join('');
    } else {
        strategiesGrid.innerHTML = '<p class="no-results">No feasible strategies found. Consider adjusting mix design or relaxing constraints.</p>';
    }
    
    // Comparison & Consultation
    const comparisonBox = document.getElementById('opt-comparison');
    const consultationBox = document.getElementById('opt-consultation');
    
    if (result.comparison) {
        comparisonBox.innerHTML = `
            <h4>Current vs Ideal Comparison</h4>
            <div class="comparison-grid">
                <div class="comparison-item">
                    <span class="label">Cycle Time Saving</span>
                    <span class="value positive">${result.comparison.cycle_time_gain_days.toFixed(2)} days</span>
                </div>
                <div class="comparison-item">
                    <span class="label">Cost Saving</span>
                    <span class="value positive">₹${result.comparison.cost_saving_inr.toLocaleString()}</span>
                </div>
            </div>
        `;
        comparisonBox.classList.remove('hidden');
        
        if (result.comparison.personalized_consultation && result.comparison.personalized_consultation.length > 0) {
            consultationBox.innerHTML = `
                <h4>Recommendations</h4>
                <ul>${result.comparison.personalized_consultation.map(tip => `<li>${tip}</li>`).join('')}</ul>
            `;
            consultationBox.classList.remove('hidden');
        }
    } else {
        comparisonBox.classList.add('hidden');
        consultationBox.classList.add('hidden');
    }
}

function resetOptimizationForm() {
    document.getElementById('optimizationForm').reset();
    document.getElementById('optimization-results').classList.add('hidden');
    document.querySelectorAll('.city-btn').forEach(btn => btn.classList.remove('active'));
}

// ===================== Prediction =====================
async function runPrediction(e) {
    e.preventDefault();
    
    const requestBody = {
        mix: {
            cement: parseFloat(document.getElementById('pred-cement').value),
            water: parseFloat(document.getElementById('pred-water').value),
            coarse_aggregate: parseFloat(document.getElementById('pred-coarse').value),
            fine_aggregate: parseFloat(document.getElementById('pred-fine').value),
            blast_furnace_slag: parseFloat(document.getElementById('pred-slag').value),
            fly_ash: parseFloat(document.getElementById('pred-flyash').value),
            superplasticizer: parseFloat(document.getElementById('pred-sp').value),
        },
        age_days: parseFloat(document.getElementById('pred-age').value),
        curing_temp_c: parseFloat(document.getElementById('pred-temp').value),
        curing_method: parseInt(document.getElementById('pred-method').value),
    };

    try {
        const result = await apiCall('/predict', 'POST', requestBody);
        document.getElementById('pred-strength-value').textContent = result.predicted_strength_mpa.toFixed(2);
        document.getElementById('prediction-result').classList.remove('hidden');
        showToast('Prediction complete!', 'success');
    } catch (error) {
        console.error('Prediction failed:', error);
    }
}

async function simulateCurve() {
    const requestBody = {
        mix: {
            cement: parseFloat(document.getElementById('pred-cement').value),
            water: parseFloat(document.getElementById('pred-water').value),
            coarse_aggregate: parseFloat(document.getElementById('pred-coarse').value),
            fine_aggregate: parseFloat(document.getElementById('pred-fine').value),
            blast_furnace_slag: parseFloat(document.getElementById('pred-slag').value),
            fly_ash: parseFloat(document.getElementById('pred-flyash').value),
            superplasticizer: parseFloat(document.getElementById('pred-sp').value),
        },
        curing_temp_c: parseFloat(document.getElementById('pred-temp').value),
        curing_method: parseInt(document.getElementById('pred-method').value),
        target_strength_mpa: 20,
        ages_days: [0.25, 0.5, 1, 2, 3, 5, 7, 10, 14, 21, 28, 35, 42, 56],
    };

    try {
        showToast('Simulating strength curve...', 'info');
        const result = await apiCall('/simulate', 'POST', requestBody);
        renderStrengthCurve(result);
        document.getElementById('curve-chart-container').classList.remove('hidden');
        showToast('Curve simulation complete!', 'success');
    } catch (error) {
        console.error('Simulation failed:', error);
    }
}

function renderStrengthCurve(data) {
    const ctx = document.getElementById('strengthCurveChart').getContext('2d');
    
    if (strengthCurveChart) {
        strengthCurveChart.destroy();
    }
    
    // Dark theme gradient
    const gradient = ctx.createLinearGradient(0, 0, 0, 300);
    gradient.addColorStop(0, 'rgba(99, 102, 241, 0.4)');
    gradient.addColorStop(1, 'rgba(99, 102, 241, 0)');
    
    strengthCurveChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.curve.map(p => p.age_days),
            datasets: [{
                label: 'Compressive Strength (MPa)',
                data: data.curve.map(p => p.strength_mpa),
                borderColor: '#6366f1',
                backgroundColor: gradient,
                fill: true,
                tension: 0.4,
                borderWidth: 3,
                pointBackgroundColor: '#6366f1',
                pointBorderColor: '#fff',
                pointRadius: 4,
                pointHoverRadius: 6,
            }, {
                label: 'Target Strength',
                data: data.curve.map(() => data.target_strength_mpa),
                borderColor: '#22d3ee',
                borderDash: [8, 4],
                fill: false,
                pointRadius: 0,
                borderWidth: 2,
            }]
        },
        options: {
            responsive: true,
            plugins: {
                title: {
                    display: true,
                    text: `Strength Development (Demould: ${data.demould_time_days ? data.demould_time_days.toFixed(2) + ' days' : 'N/A'})`,
                    color: '#f1f5f9',
                    font: { size: 14, weight: 600 }
                },
                legend: {
                    labels: { color: '#94a3b8' }
                }
            },
            scales: {
                x: {
                    title: { display: true, text: 'Age (days)', color: '#94a3b8' },
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    ticks: { color: '#64748b' }
                },
                y: {
                    title: { display: true, text: 'Strength (MPa)', color: '#94a3b8' },
                    beginAtZero: true,
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    ticks: { color: '#64748b' }
                }
            }
        }
    });
}

// ===================== Weather =====================
async function fetchWeather(e) {
    e.preventDefault();
    const place = document.getElementById('weather-place').value.trim();
    if (!place) {
        showToast('Please enter a location', 'error');
        return;
    }

    try {
        showToast('Fetching weather data...', 'info');
        const result = await apiCall(`/live-conditions?place=${encodeURIComponent(place)}`);
        lastWeatherData = result;
        displayWeatherResult(result);
        showToast('Weather data loaded!', 'success');
    } catch (error) {
        console.error('Weather fetch failed:', error);
    }
}

function displayWeatherResult(data) {
    document.getElementById('weather-place-name').textContent = data.place;
    document.getElementById('weather-country').textContent = data.country;
    document.getElementById('weather-temp').textContent = data.ambient_temp_c;
    document.getElementById('weather-humidity').textContent = data.relative_humidity_pct;
    document.getElementById('weather-rainfall').textContent = data.rainfall_mm_day;
    document.getElementById('weather-region').textContent = data.region_suggested;
    document.getElementById('weather-result').classList.remove('hidden');
}

function useWeatherForOptimization() {
    if (!lastWeatherData) {
        showToast('No weather data available', 'error');
        return;
    }
    
    document.getElementById('opt-ambient').value = lastWeatherData.ambient_temp_c;
    document.getElementById('opt-humidity').value = lastWeatherData.relative_humidity_pct;
    document.getElementById('opt-rainfall').value = lastWeatherData.rainfall_mm_day;
    document.getElementById('opt-region').value = lastWeatherData.region_suggested;
    
    // Switch to optimization tab
    document.querySelector('[data-section="optimization"]').click();
    showToast('Weather data applied to optimization form', 'success');
}

// ===================== Mix Designs CRUD =====================
async function loadMixDesigns() {
    try {
        const mixes = await apiCall('/mix-designs');
        renderMixDesignsList(mixes);
        document.getElementById('stat-mix-count').textContent = mixes.length;
    } catch (error) {
        document.getElementById('mix-designs-list').innerHTML = '<p class="error">Failed to load mix designs</p>';
    }
}

function renderMixDesignsList(mixes) {
    const container = document.getElementById('mix-designs-list');
    if (mixes.length === 0) {
        container.innerHTML = '<p class="no-data">No mix designs yet. Create one to get started!</p>';
        return;
    }
    
    container.innerHTML = mixes.map(mix => `
        <div class="data-card">
            <div class="card-header">
                <h4>${mix.name}</h4>
                <div class="card-actions">
                    <button class="btn btn-sm btn-secondary" onclick='editMixDesign(${JSON.stringify(mix)})'>Edit</button>
                    <button class="btn btn-sm btn-danger" onclick="deleteMixDesign('${mix.id}')">Delete</button>
                </div>
            </div>
            <p class="card-description">${mix.description || 'No description'}</p>
            <div class="card-details">
                <span>Cement: ${mix.mix.cement} kg</span>
                <span>Water: ${mix.mix.water} kg</span>
                <span>W/C: ${(mix.mix.water / mix.mix.cement).toFixed(2)}</span>
            </div>
        </div>
    `).join('');
}

function showMixDesignForm() {
    document.getElementById('mix-design-form').classList.remove('hidden');
    document.getElementById('mix-form-title').textContent = 'Create Mix Design';
    document.getElementById('mixDesignForm').reset();
    document.getElementById('mix-id').value = '';
}

function hideMixDesignForm() {
    document.getElementById('mix-design-form').classList.add('hidden');
}

function editMixDesign(mix) {
    document.getElementById('mix-design-form').classList.remove('hidden');
    document.getElementById('mix-form-title').textContent = 'Edit Mix Design';
    document.getElementById('mix-id').value = mix.id;
    document.getElementById('mix-name').value = mix.name;
    document.getElementById('mix-description').value = mix.description || '';
    document.getElementById('mix-cement').value = mix.mix.cement;
    document.getElementById('mix-water').value = mix.mix.water;
    document.getElementById('mix-coarse').value = mix.mix.coarse_aggregate;
    document.getElementById('mix-fine').value = mix.mix.fine_aggregate;
    document.getElementById('mix-slag').value = mix.mix.blast_furnace_slag || 0;
    document.getElementById('mix-flyash').value = mix.mix.fly_ash || 0;
    document.getElementById('mix-sp').value = mix.mix.superplasticizer || 0;
}

async function saveMixDesign(e) {
    e.preventDefault();
    const id = document.getElementById('mix-id').value;
    const data = {
        name: document.getElementById('mix-name').value,
        description: document.getElementById('mix-description').value,
        mix: {
            cement: parseFloat(document.getElementById('mix-cement').value),
            water: parseFloat(document.getElementById('mix-water').value),
            coarse_aggregate: parseFloat(document.getElementById('mix-coarse').value),
            fine_aggregate: parseFloat(document.getElementById('mix-fine').value),
            blast_furnace_slag: parseFloat(document.getElementById('mix-slag').value),
            fly_ash: parseFloat(document.getElementById('mix-flyash').value),
            superplasticizer: parseFloat(document.getElementById('mix-sp').value),
        }
    };

    try {
        if (id) {
            await apiCall(`/mix-designs/${id}`, 'PUT', data);
            showToast('Mix design updated!', 'success');
        } else {
            await apiCall('/mix-designs', 'POST', data);
            showToast('Mix design created!', 'success');
        }
        hideMixDesignForm();
        loadMixDesigns();
    } catch (error) {
        console.error('Save failed:', error);
    }
}

async function deleteMixDesign(id) {
    if (!confirm('Are you sure you want to delete this mix design?')) return;
    
    try {
        await apiCall(`/mix-designs/${id}`, 'DELETE');
        showToast('Mix design deleted!', 'success');
        loadMixDesigns();
    } catch (error) {
        console.error('Delete failed:', error);
    }
}

// ===================== Projects CRUD =====================
async function loadProjects() {
    try {
        const projects = await apiCall('/projects');
        renderProjectsList(projects);
        document.getElementById('stat-project-count').textContent = projects.length;
    } catch (error) {
        document.getElementById('projects-list').innerHTML = '<p class="error">Failed to load projects</p>';
    }
}

function renderProjectsList(projects) {
    const container = document.getElementById('projects-list');
    if (projects.length === 0) {
        container.innerHTML = '<p class="no-data">No projects yet. Create one to get started!</p>';
        return;
    }
    
    container.innerHTML = projects.map(p => `
        <div class="data-card">
            <div class="card-header">
                <h4>${p.name}</h4>
                <div class="card-actions">
                    <button class="btn btn-sm btn-secondary" onclick='editProject(${JSON.stringify(p)})'>Edit</button>
                    <button class="btn btn-sm btn-danger" onclick="deleteProject('${p.id}')">Delete</button>
                </div>
            </div>
            <p class="card-description">${p.description || 'No description'}</p>
            <div class="card-details">
                <span>Type: ${p.project_type}</span>
                <span>Element: ${p.element_type}</span>
                <span>Region: ${p.region}</span>
                <span>Target: ${p.target_strength_mpa} MPa</span>
            </div>
        </div>
    `).join('');
}

function showProjectForm() {
    document.getElementById('project-form').classList.remove('hidden');
    document.getElementById('project-form-title').textContent = 'Create Project';
    document.getElementById('projectForm').reset();
    document.getElementById('project-id').value = '';
}

function hideProjectForm() {
    document.getElementById('project-form').classList.add('hidden');
}

function editProject(project) {
    document.getElementById('project-form').classList.remove('hidden');
    document.getElementById('project-form-title').textContent = 'Edit Project';
    document.getElementById('project-id').value = project.id;
    document.getElementById('project-name').value = project.name;
    document.getElementById('project-description').value = project.description || '';
    document.getElementById('project-type').value = project.project_type;
    document.getElementById('project-element').value = project.element_type;
    document.getElementById('project-region').value = project.region;
    document.getElementById('project-target').value = project.target_strength_mpa;
    document.getElementById('project-moulds').value = project.num_moulds;
}

async function saveProject(e) {
    e.preventDefault();
    const id = document.getElementById('project-id').value;
    const data = {
        name: document.getElementById('project-name').value,
        description: document.getElementById('project-description').value,
        project_type: document.getElementById('project-type').value,
        element_type: document.getElementById('project-element').value,
        region: document.getElementById('project-region').value,
        target_strength_mpa: parseFloat(document.getElementById('project-target').value),
        num_moulds: parseInt(document.getElementById('project-moulds').value),
    };

    try {
        if (id) {
            await apiCall(`/projects/${id}`, 'PUT', data);
            showToast('Project updated!', 'success');
        } else {
            await apiCall('/projects', 'POST', data);
            showToast('Project created!', 'success');
        }
        hideProjectForm();
        loadProjects();
    } catch (error) {
        console.error('Save failed:', error);
    }
}

async function deleteProject(id) {
    if (!confirm('Are you sure you want to delete this project?')) return;
    
    try {
        await apiCall(`/projects/${id}`, 'DELETE');
        showToast('Project deleted!', 'success');
        loadProjects();
    } catch (error) {
        console.error('Delete failed:', error);
    }
}

// ===================== Model Analytics =====================
async function loadModelInsights() {
    try {
        const insights = await apiCall('/model-insights');
        displayModelMetrics(insights.model_metrics);
        renderShapImportanceChart(insights.shap_importance);
    } catch (error) {
        console.error('Failed to load model insights:', error);
    }
}

function displayModelMetrics(metrics) {
    document.getElementById('metric-r2').textContent = (metrics.r2 * 100).toFixed(1) + '%';
    document.getElementById('metric-rmse').textContent = metrics.rmse.toFixed(2);
    document.getElementById('metric-mae').textContent = metrics.mae.toFixed(2);
    document.getElementById('metric-samples').textContent = metrics.n_samples.toLocaleString();
}

function renderShapImportanceChart(shapData) {
    const ctx = document.getElementById('shapImportanceChart').getContext('2d');
    
    if (shapImportanceChart) {
        shapImportanceChart.destroy();
    }
    
    // Sort by importance and take top 12
    const sorted = [...shapData].sort((a, b) => b.importance - a.importance).slice(0, 12);
    
    shapImportanceChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: sorted.map(d => d.feature.replace(/_/g, ' ')),
            datasets: [{
                label: 'SHAP Importance',
                data: sorted.map(d => d.importance),
                backgroundColor: sorted.map((_, i) => 
                    i === 0 ? '#ef4444' : 
                    i < 3 ? '#f59e0b' : 
                    '#6366f1'
                ),
                borderRadius: 6,
                borderSkipped: false,
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            plugins: {
                legend: { display: false },
                title: {
                    display: true,
                    text: 'Top 12 Features by SHAP Value',
                    color: '#f1f5f9',
                    font: { size: 14, weight: 600 }
                }
            },
            scales: {
                x: {
                    title: { display: true, text: 'Mean |SHAP Value|', color: '#94a3b8' },
                    beginAtZero: true,
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    ticks: { color: '#64748b' }
                },
                y: {
                    grid: { display: false },
                    ticks: { color: '#94a3b8', font: { size: 11 } }
                }
            }
        }
    });
}

// ===================== Utility Functions =====================
async function updateStats() {
    try {
        const [mixes, projects] = await Promise.all([
            apiCall('/mix-designs'),
            apiCall('/projects')
        ]);
        document.getElementById('stat-mix-count').textContent = mixes.length;
        document.getElementById('stat-project-count').textContent = projects.length;
    } catch (e) {
        // Ignore errors for stats
    }
}
