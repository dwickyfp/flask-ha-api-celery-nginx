"""
Streamlit monitoring dashboard for the HA API system.
"""

import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
import json
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
API_BASE_URL = os.getenv('API_BASE_URL', 'http://localhost')
REFRESH_INTERVAL = 30  # seconds

# Page configuration
st.set_page_config(
    page_title="HA API Monitoring Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)


def get_auth_headers():
    """Get authentication headers if token is stored in session."""
    if 'access_token' in st.session_state:
        return {'Authorization': f'Bearer {st.session_state.access_token}'}
    return {}


def authenticate():
    """Authenticate user and store token."""
    st.sidebar.header("🔐 Authentication")
    
    if 'access_token' not in st.session_state:
        with st.sidebar.form("login_form"):
            username = st.text_input("Username", value="admin")
            password = st.text_input("Password", type="password", value="admin123")
            submit = st.form_submit_button("Login")
            
            if submit:
                try:
                    response = requests.post(
                        f"{API_BASE_URL}/auth/login",
                        json={'username': username, 'password': password}
                    )
                    
                    if response.status_code == 200:
                        data = response.json()
                        st.session_state.access_token = data['access_token']
                        st.session_state.user = data['user']
                        st.sidebar.success("Logged in successfully!")
                        st.rerun()
                    else:
                        st.sidebar.error("Login failed!")
                except Exception as e:
                    st.sidebar.error(f"Connection error: {e}")
        
        return False
    else:
        st.sidebar.success(f"Logged in as: {st.session_state.user['username']}")
        if st.sidebar.button("Logout"):
            try:
                requests.post(
                    f"{API_BASE_URL}/auth/logout",
                    headers=get_auth_headers()
                )
            except:
                pass
            
            # Clear session
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()
        
        return True


def fetch_data(endpoint):
    """Fetch data from API endpoint."""
    try:
        response = requests.get(
            f"{API_BASE_URL}{endpoint}",
            headers=get_auth_headers(),
            timeout=10
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"API Error: {response.status_code}")
            return None
    except Exception as e:
        st.error(f"Connection error: {e}")
        return None


def display_system_overview():
    """Display system overview metrics."""
    st.header("🖥️ System Overview")
    
    # Fetch health data
    health_data = fetch_data("/health/status")
    metrics_data = fetch_data("/health/metrics")
    
    if health_data and metrics_data:
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            status_color = "green" if health_data['status'] == 'healthy' else "red"
            st.metric("System Status", health_data['status'].title())
            st.markdown(f"<div style='color: {status_color}'>●</div>", unsafe_allow_html=True)
        
        with col2:
            if 'system' in metrics_data and isinstance(metrics_data['system'], dict):
                cpu_usage = metrics_data['system'].get('cpu_usage_percent', 0)
                st.metric("CPU Usage", f"{cpu_usage:.1f}%")
        
        with col3:
            if 'system' in metrics_data and isinstance(metrics_data['system'], dict):
                memory_usage = metrics_data['system'].get('memory_usage_percent', 0)
                st.metric("Memory Usage", f"{memory_usage:.1f}%")
        
        with col4:
            if 'system' in metrics_data and isinstance(metrics_data['system'], dict):
                disk_usage = metrics_data['system'].get('disk_usage_percent', 0)
                st.metric("Disk Usage", f"{disk_usage:.1f}%")
        
        # System metrics charts
        if 'system' in metrics_data and isinstance(metrics_data['system'], dict):
            system_data = metrics_data['system']
            
            col1, col2 = st.columns(2)
            
            with col1:
                # CPU and Memory usage gauge
                fig = go.Figure()
                
                fig.add_trace(go.Indicator(
                    mode="gauge+number+delta",
                    value=system_data.get('cpu_usage_percent', 0),
                    domain={'x': [0, 1], 'y': [0, 1]},
                    title={'text': "CPU Usage %"},
                    gauge={
                        'axis': {'range': [None, 100]},
                        'bar': {'color': "darkblue"},
                        'steps': [
                            {'range': [0, 50], 'color': "lightgray"},
                            {'range': [50, 80], 'color': "yellow"},
                            {'range': [80, 100], 'color': "red"}
                        ],
                        'threshold': {
                            'line': {'color': "red", 'width': 4},
                            'thickness': 0.75,
                            'value': 90
                        }
                    }
                ))
                
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                # Memory usage gauge
                fig = go.Figure()
                
                fig.add_trace(go.Indicator(
                    mode="gauge+number+delta",
                    value=system_data.get('memory_usage_percent', 0),
                    domain={'x': [0, 1], 'y': [0, 1]},
                    title={'text': "Memory Usage %"},
                    gauge={
                        'axis': {'range': [None, 100]},
                        'bar': {'color': "darkgreen"},
                        'steps': [
                            {'range': [0, 50], 'color': "lightgray"},
                            {'range': [50, 80], 'color': "yellow"},
                            {'range': [80, 100], 'color': "red"}
                        ],
                        'threshold': {
                            'line': {'color': "red", 'width': 4},
                            'thickness': 0.75,
                            'value': 90
                        }
                    }
                ))
                
                st.plotly_chart(fig, use_container_width=True)


def display_node_status():
    """Display node status and heartbeats."""
    st.header("🔗 Node Status")
    
    nodes_data = fetch_data("/health/nodes")
    
    if nodes_data:
        nodes = nodes_data['nodes']
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Nodes", nodes_data['total_nodes'])
        
        with col2:
            st.metric("Active Nodes", nodes_data['active_nodes'])
        
        with col3:
            inactive_nodes = nodes_data['total_nodes'] - nodes_data['active_nodes']
            st.metric("Inactive Nodes", inactive_nodes)
        
        # Nodes table
        if nodes:
            df = pd.DataFrame(nodes)
            
            # Format the dataframe for display
            display_df = df[[
                'node_id', 'hostname', 'ip_address', 'status',
                'cpu_usage', 'memory_usage', 'disk_usage',
                'is_active', 'last_heartbeat'
            ]].copy()
            
            # Format numeric columns
            for col in ['cpu_usage', 'memory_usage', 'disk_usage']:
                if col in display_df.columns:
                    display_df[col] = display_df[col].apply(lambda x: f"{x:.1f}%" if pd.notnull(x) else "N/A")
            
            # Format timestamp
            display_df['last_heartbeat'] = pd.to_datetime(display_df['last_heartbeat']).dt.strftime('%Y-%m-%d %H:%M:%S')
            
            st.dataframe(display_df, use_container_width=True)
            
            # Node status visualization
            active_count = len([n for n in nodes if n['is_active']])
            inactive_count = len(nodes) - active_count
            
            fig = px.pie(
                values=[active_count, inactive_count],
                names=['Active', 'Inactive'],
                title="Node Status Distribution",
                color_discrete_sequence=['green', 'red']
            )
            
            st.plotly_chart(fig, use_container_width=True)


def display_task_monitoring():
    """Display task execution monitoring."""
    st.header("⚙️ Task Monitoring")
    
    task_stats = fetch_data("/tasks/stats")
    
    if task_stats:
        # Task statistics
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Task Status Distribution")
            if 'status_distribution' in task_stats:
                status_data = task_stats['status_distribution']
                if status_data:
                    df = pd.DataFrame(list(status_data.items()), columns=['Status', 'Count'])
                    fig = px.bar(df, x='Status', y='Count', title="Tasks by Status")
                    st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.subheader("Task Type Distribution")
            if 'task_distribution' in task_stats:
                task_data = task_stats['task_distribution']
                if task_data:
                    df = pd.DataFrame(list(task_data.items()), columns=['Task Type', 'Count'])
                    fig = px.pie(df, values='Count', names='Task Type', title="Tasks by Type")
                    st.plotly_chart(fig, use_container_width=True)
        
        # Recent tasks
        st.subheader("Recent Tasks")
        if 'recent_tasks' in task_stats and task_stats['recent_tasks']:
            recent_df = pd.DataFrame(task_stats['recent_tasks'])
            
            # Format the dataframe
            display_columns = ['task_id', 'task_name', 'status', 'created_at']
            if 'completed_at' in recent_df.columns:
                display_columns.append('completed_at')
            
            display_df = recent_df[display_columns].copy()
            
            # Format timestamps
            for col in ['created_at', 'completed_at']:
                if col in display_df.columns:
                    display_df[col] = pd.to_datetime(display_df[col]).dt.strftime('%Y-%m-%d %H:%M:%S')
            
            st.dataframe(display_df, use_container_width=True)


def display_api_metrics():
    """Display API metrics and statistics."""
    st.header("📊 API Metrics")
    
    api_metrics = fetch_data("/api/metrics")
    
    if api_metrics:
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Requests", api_metrics.get('total_requests', 0))
        
        with col2:
            st.metric("Today's Requests", api_metrics.get('today_requests', 0))
        
        with col3:
            st.metric("Total Users", api_metrics.get('total_users', 0))
        
        with col4:
            st.metric("Active Users", api_metrics.get('active_users', 0))


def main():
    """Main dashboard function."""
    st.title("🚀 HA API Monitoring Dashboard")
    st.markdown("Real-time monitoring for High Availability API system")
    
    # Authentication
    if not authenticate():
        st.info("Please login to access the dashboard.")
        return
    
    # Auto-refresh toggle
    auto_refresh = st.sidebar.checkbox("Auto Refresh", value=True)
    refresh_interval = st.sidebar.slider("Refresh Interval (seconds)", 10, 120, REFRESH_INTERVAL)
    
    if st.sidebar.button("🔄 Refresh Now"):
        st.rerun()
    
    # Display sections
    display_system_overview()
    st.divider()
    
    display_node_status()
    st.divider()
    
    display_task_monitoring()
    st.divider()
    
    display_api_metrics()
    
    # Auto refresh
    if auto_refresh:
        time.sleep(refresh_interval)
        st.rerun()


if __name__ == "__main__":
    main()
