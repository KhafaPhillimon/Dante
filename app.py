import dash
from dash import dcc, html, Input, Output, State, dash_table, callback_context
import pandas as pd
import plotly.graph_objects as go

# 1. Load and Clean Data
df_raw = pd.read_csv("data/cybernova_iis_logs.csv", parse_dates=["datetime"])
critical = ["datetime", "cs_uri_stem", "country_code", "sc_status"]
df = df_raw.dropna(subset=critical).copy()
df = df[df["cs_method"].isin(["GET", "POST", "PUT", "DELETE"])]
df = df[df["sc_status"].between(100, 599)]

df["month"] = df["datetime"].dt.to_period("M").astype(str)
df["is_demo"] = df["cs_uri_stem"] == "/schedule-demo"
df["service"] = df["cs_uri_stem"].map({
    "/": "Home", "/schedule-demo": "Schedule Demo", "/ai-assistant": "AI Assistant",
    "/prototype": "Prototype", "/events": "Events", "/pricing": "Pricing",
    "/about": "About", "/contact": "Contact"
}).fillna(df["cs_uri_stem"])

months = sorted(df["month"].unique())
countries = sorted(df["country"].dropna().unique())
services = sorted(df["service"].dropna().unique())

# 2. Initialize Dash App
app = dash.Dash(__name__, title="CyberNova Analytics", suppress_callback_exceptions=True)
server = app.server  # Expose Flask server for gunicorn

# 3. Premium Black & White Theme for Plotly
template = "simple_white"
chart_colors = ["#00B4D8", "#1B3A6B", "#F77F00", "#48CAE4", "#023E8A", "#0096C7", "#90E0EF", "#FFB703"]

def apply_common_layout(fig):
    fig.update_layout(
        template=template,
        margin=dict(l=40, r=40, t=40, b=40),
        font=dict(family="Inter, sans-serif", size=14, color="#000000"),
        hoverlabel=dict(bgcolor="white", font_size=14, font_family="Inter")
    )
    return fig

# 4. App Layout
app.layout = html.Div(id="app-wrapper", children=[
    dcc.Location(id='url', refresh=False),
    
    html.Div(className="sidebar", children=[
        html.Div(className="brand", children=[
            html.Img(src="/assets/logo.png", className="brand-logo"),
            html.Div("CyberNova", className="brand-name")
        ]),
        html.Div(className="nav-menu", children=[
            dcc.Link([html.I(className="fa-solid fa-house"), "Overview"], href='/', id='link-overview', className='nav-link'),
            dcc.Link([html.I(className="fa-solid fa-chart-line"), "Traffic & Volume"], href='/volume', id='link-volume', className='nav-link'),
            dcc.Link([html.I(className="fa-solid fa-earth-africa"), "Geographic"], href='/geographic', id='link-geographic', className='nav-link'),
            dcc.Link([html.I(className="fa-solid fa-layer-group"), "Services"], href='/services', id='link-services', className='nav-link'),
            dcc.Link([html.I(className="fa-solid fa-bullseye"), "Conversions"], href='/conversions', id='link-conversions', className='nav-link'),
            dcc.Link([html.I(className="fa-solid fa-wand-sparkles"), "Predictive Forecast"], href='/forecast', id='link-forecast', className='nav-link'),
            dcc.Link([html.I(className="fa-solid fa-table-list"), "Log Explorer"], href='/logs', id='link-logs', className='nav-link'),
        ]),
        
        html.Div(className="filters-area", children=[
            html.Div("Global Filters", className="filter-label", style={"textTransform": "uppercase", "marginBottom": "16px", "letterSpacing": "1px", "fontSize": "11px"}),
            
            html.Div(className="filter-group", children=[
                html.Div("Month", className="filter-label"),
                dcc.Dropdown(
                    id="filter-month",
                    options=[{"label": "All Months", "value": "ALL"}] + [{"label": m, "value": m} for m in months],
                    value="ALL", clearable=False,
                    style={"color": "#1E293B", "fontSize": "13px"}
                )
            ]),
            html.Div(className="filter-group", children=[
                html.Div("Country", className="filter-label"),
                dcc.Dropdown(
                    id="filter-country",
                    options=[{"label": "All Countries", "value": "ALL"}] + [{"label": c, "value": c} for c in countries],
                    value="ALL", clearable=False,
                    style={"color": "#1E293B", "fontSize": "13px"}
                )
            ]),
            html.Div(className="filter-group", children=[
                html.Div("Service", className="filter-label"),
                dcc.Dropdown(
                    id="filter-service",
                    options=[{"label": "All Services", "value": "ALL"}] + [{"label": s, "value": s} for s in services],
                    value="ALL", clearable=False,
                    style={"color": "#1E293B", "fontSize": "13px"}
                )
            ]),
            html.Div(className="filter-group", children=[
                html.Div("HTTP Method", className="filter-label"),
                dcc.Dropdown(
                    id="filter-method",
                    options=[{"label": "All Methods", "value": "ALL"}, {"label": "GET", "value": "GET"}, {"label": "POST", "value": "POST"}, {"label": "PUT", "value": "PUT"}, {"label": "DELETE", "value": "DELETE"}],
                    value="ALL", clearable=False,
                    style={"color": "#1E293B", "fontSize": "13px"}
                )
            ]),
            html.Div(className="filter-group", children=[
                html.Div("Status Code", className="filter-label"),
                dcc.Dropdown(
                    id="filter-status",
                    options=[{"label": "All Statuses", "value": "ALL"}, {"label": "2xx Success", "value": "2xx"}, {"label": "3xx Redirect", "value": "3xx"}, {"label": "4xx Client Error", "value": "4xx"}, {"label": "5xx Server Error", "value": "5xx"}],
                    value="ALL", clearable=False,
                    style={"color": "#1E293B", "fontSize": "13px"}
                )
            ]),
        ]),
        
        html.Div("© 2026 CyberNova Analytics", className="sidebar-footer")
    ]),
    
    html.Div(className="main-content", id="page-content")
])

# 5. Callbacks
@app.callback(
    [Output('page-content', 'children'),
     Output('link-overview', 'className'),
     Output('link-volume', 'className'),
     Output('link-geographic', 'className'),
     Output('link-services', 'className'),
     Output('link-conversions', 'className'),
     Output('link-forecast', 'className'),
     Output('link-logs', 'className')],
    [Input('url', 'pathname'),
     Input('filter-month', 'value'),
     Input('filter-country', 'value'),
     Input('filter-service', 'value'),
     Input('filter-method', 'value'),
     Input('filter-status', 'value')]
)
def update_page(pathname, month, country, service, method, status):
    # Filter Data
    filtered_df = df.copy()
    if month != "ALL":
        filtered_df = filtered_df[filtered_df["month"] == month]
    if country != "ALL":
        filtered_df = filtered_df[filtered_df["country"] == country]
    if service != "ALL":
        filtered_df = filtered_df[filtered_df["service"] == service]
    if method != "ALL":
        filtered_df = filtered_df[filtered_df["cs_method"] == method]
    if status != "ALL":
        code_start = int(status[0]) * 100
        filtered_df = filtered_df[filtered_df["sc_status"].between(code_start, code_start + 99)]
        
    if len(filtered_df) == 0:
        empty_content = html.Div(className="page-header", children=[
            html.Div("No Data Available", className="page-title"),
            html.Div("Please adjust your filters. No records match the current criteria.", className="page-subtitle")
        ])
        classes = {k: 'nav-link' for k in ['/', '/volume', '/geographic', '/services', '/conversions', '/logs']}
        return empty_content, classes['/'], classes.get('/volume'), classes.get('/geographic'), classes.get('/services'), classes.get('/conversions'), classes.get('/logs')

    # Nav Classes
    classes = {
        '/': 'nav-link', '/volume': 'nav-link', '/geographic': 'nav-link', 
        '/services': 'nav-link', '/conversions': 'nav-link', '/forecast': 'nav-link', '/logs': 'nav-link'
    }
    if pathname is None or pathname == '' or pathname == '/overview':
        pathname = '/'
    if pathname in classes:
        classes[pathname] = 'nav-link nav-link-active'

    # Overview Page
    if pathname == '/':
        total_reqs = len(filtered_df)
        unique_countries = filtered_df["country"].nunique()
        demo_rate = (filtered_df["is_demo"].sum() / total_reqs * 100) if total_reqs > 0 else 0
        avg_time = filtered_df["time_taken"].mean()

        # Summary statistics
        mean_bytes   = filtered_df["sc_bytes"].mean()
        std_bytes    = filtered_df["sc_bytes"].std()
        min_bytes    = filtered_df["sc_bytes"].min()
        max_bytes    = filtered_df["sc_bytes"].max()

        mean_time    = filtered_df["time_taken"].mean()
        std_time     = filtered_df["time_taken"].std()
        min_time     = filtered_df["time_taken"].min()
        max_time     = filtered_df["time_taken"].max()

        demo_total   = int(filtered_df["is_demo"].sum())
        ai_total     = int((filtered_df["cs_uri_stem"] == "/ai-assistant").sum())
        success_pct  = (filtered_df["sc_status"].between(200, 299).sum() / total_reqs * 100)
        error_pct    = (filtered_df["sc_status"].between(400, 599).sum() / total_reqs * 100)

        def fmt(v, dec=0, suffix=""):
            if pd.isnull(v): return "N/A"
            return f"{v:,.{dec}f}{suffix}"

        content = html.Div([
            html.Div(className="page-header", children=[
                html.Div("Executive Overview", className="page-title"),
                html.Div("Key performance indicators based on current filters", className="page-subtitle")
            ]),
            html.Div(className="kpi-grid", children=[
                html.Div(className="kpi-card", children=[
                    html.Div(className="kpi-card-header", children=[
                        html.Div("Total Requests", className="kpi-title"),
                        html.Div(className="kpi-icon", children=[html.I(className="fa-solid fa-server")])
                    ]),
                    html.Div(f"{total_reqs:,}", className="kpi-value")
                ]),
                html.Div(className="kpi-card", children=[
                    html.Div(className="kpi-card-header", children=[
                        html.Div("Unique Countries", className="kpi-title"),
                        html.Div(className="kpi-icon", children=[html.I(className="fa-solid fa-globe")])
                    ]),
                    html.Div(f"{unique_countries}", className="kpi-value")
                ]),
                html.Div(className="kpi-card", children=[
                    html.Div(className="kpi-card-header", children=[
                        html.Div("Demo Conversion", className="kpi-title"),
                        html.Div(className="kpi-icon", children=[html.I(className="fa-solid fa-bullseye")])
                    ]),
                    html.Div(f"{demo_rate:.1f}%", className="kpi-value")
                ]),
                html.Div(className="kpi-card", children=[
                    html.Div(className="kpi-card-header", children=[
                        html.Div("Avg Response Time", className="kpi-title"),
                        html.Div(className="kpi-icon", children=[html.I(className="fa-solid fa-bolt")])
                    ]),
                    html.Div(f"{avg_time:.0f} ms" if pd.notnull(avg_time) else "0 ms", className="kpi-value")
                ])
            ]),

            # Summary Statistics Row
            html.Div(className="stats-row", children=[
                html.Div(className="stats-section", children=[
                    html.Div(className="stats-section-title", children=[
                        html.I(className="fa-solid fa-database"), "Response Payload (Bytes)"
                    ]),
                    html.Div(className="stats-metrics", children=[
                        html.Div(className="stat-item", children=[html.Div("Mean", className="stat-label"), html.Div(fmt(mean_bytes, 0), className="stat-value")]),
                        html.Div(className="stat-item", children=[html.Div("Std Dev", className="stat-label"), html.Div(fmt(std_bytes, 0), className="stat-value")]),
                        html.Div(className="stat-item", children=[html.Div("Min", className="stat-label"), html.Div(fmt(min_bytes, 0), className="stat-value")]),
                        html.Div(className="stat-item", children=[html.Div("Max", className="stat-label"), html.Div(fmt(max_bytes, 0), className="stat-value")]),
                    ])
                ]),
                html.Div(className="stats-section", children=[
                    html.Div(className="stats-section-title", children=[
                        html.I(className="fa-solid fa-stopwatch"), "Response Time (ms)"
                    ]),
                    html.Div(className="stats-metrics", children=[
                        html.Div(className="stat-item", children=[html.Div("Mean", className="stat-label"), html.Div(fmt(mean_time, 0), className="stat-value")]),
                        html.Div(className="stat-item", children=[html.Div("Std Dev", className="stat-label"), html.Div(fmt(std_time, 0), className="stat-value")]),
                        html.Div(className="stat-item", children=[html.Div("Min", className="stat-label"), html.Div(fmt(min_time, 0), className="stat-value")]),
                        html.Div(className="stat-item", children=[html.Div("Max", className="stat-label"), html.Div(fmt(max_time, 0), className="stat-value")]),
                    ])
                ]),
                html.Div(className="stats-section", children=[
                    html.Div(className="stats-section-title", children=[
                        html.I(className="fa-solid fa-chart-pie"), "Traffic Quality"
                    ]),
                    html.Div(className="stats-metrics", children=[
                        html.Div(className="stat-item", children=[html.Div("Demo Requests", className="stat-label"), html.Div(f"{demo_total:,}", className="stat-value")]),
                        html.Div(className="stat-item", children=[html.Div("AI Requests", className="stat-label"), html.Div(f"{ai_total:,}", className="stat-value")]),
                        html.Div(className="stat-item", children=[html.Div("Success Rate", className="stat-label"), html.Div(fmt(success_pct, 1, "%"), className="stat-value")]),
                        html.Div(className="stat-item", children=[html.Div("Error Rate", className="stat-label"), html.Div(fmt(error_pct, 1, "%"), className="stat-value")]),
                    ])
                ]),
            ]),

            html.Div(className="overview-charts-grid", children=[
                html.Div(className="overview-chart-card", children=[
                    html.Div("Monthly Volume Overview", className="overview-chart-title"),
                    dcc.Graph(
                        figure=apply_common_layout(go.Figure(data=[
                            go.Scatter(
                                x=filtered_df.groupby("month").size().index,
                                y=filtered_df.groupby("month").size().values,
                                mode='lines+markers', line=dict(color='#1982C4', width=3), marker=dict(color='#6A4C93', size=8)
                            )
                        ]).update_layout(xaxis_title="", yaxis_title="Requests", margin=dict(l=20, r=20, t=10, b=20))),
                        style={"height": "100%", "flexGrow": "1"}
                    )
                ]),
                html.Div(className="overview-chart-card", children=[
                    html.Div("Service Request Distribution", className="overview-chart-title"),
                    dcc.Graph(
                        figure=apply_common_layout(go.Figure(data=[
                            go.Pie(
                                labels=filtered_df.groupby("service").size().index,
                                values=filtered_df.groupby("service").size().values,
                                hole=0.7, marker=dict(colors=chart_colors, line=dict(color='#FFFFFF', width=2)),
                                textinfo='none'
                            )
                        ]).update_layout(showlegend=True, margin=dict(l=10, r=10, t=10, b=10))),
                        style={"height": "100%", "flexGrow": "1"}
                    )
                ])
            ])
        ])

    # Volume Page
    elif pathname == '/volume':
        vol_data = filtered_df.groupby("month").size().reset_index(name="count")
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=vol_data["month"], y=vol_data["count"],
            mode='lines+markers', line=dict(color='#1982C4', width=4), marker=dict(color='#6A4C93', size=10, line=dict(color='white', width=2))
        ))
        fig = apply_common_layout(fig)
        fig.update_layout(xaxis_title="Month", yaxis_title="Number of Requests", hovermode="x unified")
        
        content = html.Div([
            html.Div(className="page-header", children=[
                html.Div("Monthly Traffic Volume", className="page-title"),
                html.Div("Analysis of request volume trends over time.", className="page-subtitle")
            ]),
            html.Div(className="chart-container", children=[dcc.Graph(figure=fig, style={"height": "100%", "width": "100%"})])
        ], style={"height": "100%", "display": "flex", "flexDirection": "column"})

    # Geographic Page
    elif pathname == '/geographic':
        country_data = filtered_df.groupby("country").size().nlargest(10).reset_index(name="count")
        fig = go.Figure()
        fig.add_trace(go.Bar(
            y=country_data["country"][::-1], x=country_data["count"][::-1],
            orientation='h', marker_color='#FF595E'
        ))
        fig = apply_common_layout(fig)
        fig.update_layout(xaxis_title="Total Requests", yaxis_title="")
        
        content = html.Div([
            html.Div(className="page-header", children=[
                html.Div("Geographic Distribution", className="page-title"),
                html.Div("Top performing countries by total web server requests.", className="page-subtitle")
            ]),
            html.Div(className="chart-container", children=[dcc.Graph(figure=fig, style={"height": "100%", "width": "100%"})])
        ], style={"height": "100%", "display": "flex", "flexDirection": "column"})

    # Services Page
    elif pathname == '/services':
        svc_data = filtered_df.groupby("service").size().reset_index(name="count")
        fig = go.Figure()
        fig.add_trace(go.Pie(
            labels=svc_data["service"], values=svc_data["count"],
            hole=0.6, marker=dict(colors=chart_colors, line=dict(color='#FFFFFF', width=2)),
            textinfo='percent+label', textfont_size=14
        ))
        fig = apply_common_layout(fig)
        fig.update_layout(showlegend=False)
        
        content = html.Div([
            html.Div(className="page-header", children=[
                html.Div("Service Distribution", className="page-title"),
                html.Div("Breakdown of traffic by requested CyberNova service/page.", className="page-subtitle")
            ]),
            html.Div(className="chart-container", children=[dcc.Graph(figure=fig, style={"height": "100%", "width": "100%"})])
        ], style={"height": "100%", "display": "flex", "flexDirection": "column"})

    # Conversions Page
    elif pathname == '/conversions':
        country_stats = filtered_df.groupby("country").agg(
            requests=("cs_uri_stem", "count"),
            demos=("is_demo", "sum")
        ).reset_index()
        country_stats["demo_rate"] = country_stats["demos"] / country_stats["requests"] * 100
        country_stats = country_stats[country_stats["requests"] >= 10] # Filter small sample sizes
        
        fig = go.Figure()
        if len(country_stats) > 0:
            fig.add_trace(go.Scatter(
                x=country_stats["requests"], y=country_stats["demo_rate"], mode='markers', text=country_stats["country"],
                marker=dict(size=[min(r / 50 + 10, 50) for r in country_stats["requests"]], color='#8AC926', line=dict(width=1, color='#FFFFFF')),
                hovertemplate="<b>%{text}</b><br>Requests: %{x}<br>Demo Rate: %{y:.1f}%<extra></extra>"
            ))
        fig = apply_common_layout(fig)
        fig.update_layout(xaxis_title="Total Requests Volume", yaxis_title="Schedule-Demo Conversion Rate (%)")
        
        content = html.Div([
            html.Div(className="page-header", children=[
                html.Div("Traffic vs Conversions", className="page-title"),
                html.Div("Correlation between country traffic volume and schedule-demo conversion rate.", className="page-subtitle")
            ]),
            html.Div(className="chart-container", children=[dcc.Graph(figure=fig, style={"height": "100%", "width": "100%"})])
        ], style={"height": "100%", "display": "flex", "flexDirection": "column"})

    # Logs Page
    elif pathname == '/logs':
        display_df = filtered_df[["date", "time", "c_ip", "cs_method", "service", "sc_status", "time_taken", "country"]].reset_index(drop=True)
        total_rows = len(display_df)
        page_size = 20
        total_pages = max(1, (total_rows + page_size - 1) // page_size)
        
        content = html.Div([
            html.Div(className="page-header", children=[
                html.Div("Log Explorer", className="page-title"),
                html.Div(f"Raw IIS web server logs — {total_rows:,} records matching current filters.", className="page-subtitle")
            ]),
            # Store filtered data and page state
            dcc.Store(id="log-store", data=display_df.to_dict('records')),
            dcc.Store(id="log-page", data=0),
            html.Div(style={"background": "#fff", "borderRadius": "16px", "border": "1px solid #E2E8F0", "boxShadow": "0 4px 20px rgba(0,0,0,0.05)", "overflow": "hidden"}, children=[
                # Pagination Top Bar
                html.Div(style={"display": "flex", "justifyContent": "space-between", "alignItems": "center", "padding": "16px 24px", "borderBottom": "1px solid #E2E8F0", "backgroundColor": "#f8fafc"}, children=[
                    html.Div(id="log-page-info", style={"fontSize": "14px", "color": "#64748B", "fontWeight": "500"}),
                    html.Div(style={"display": "flex", "gap": "10px"}, children=[
                        html.Button([
                            html.I(className="fa-solid fa-chevron-left", style={"marginRight": "6px"}), "Previous"
                        ], id="log-prev", n_clicks=0, style={
                            "background": "#0B192C", "color": "white", "border": "none",
                            "padding": "10px 20px", "borderRadius": "8px", "cursor": "pointer",
                            "fontFamily": "Inter, sans-serif", "fontSize": "14px", "fontWeight": "600",
                            "display": "flex", "alignItems": "center"
                        }),
                        html.Button([
                            "Next", html.I(className="fa-solid fa-chevron-right", style={"marginLeft": "6px"})
                        ], id="log-next", n_clicks=0, style={
                            "background": "#00B4D8", "color": "white", "border": "none",
                            "padding": "10px 20px", "borderRadius": "8px", "cursor": "pointer",
                            "fontFamily": "Inter, sans-serif", "fontSize": "14px", "fontWeight": "600",
                            "display": "flex", "alignItems": "center"
                        }),
                    ])
                ]),
                # Table
                html.Div(id="log-table-wrapper", style={"overflowX": "auto"})
            ])
        ])
        
    # Forecast Page
    elif pathname == '/forecast':
        # Simple predictive model: Daily demo requests and a trend line
        demo_df = df[df["is_demo"]].copy()
        demo_df["date_only"] = demo_df["datetime"].dt.date
        daily_demos = demo_df.groupby("date_only").size().reset_index(name="count")
        daily_demos["date_only"] = pd.to_datetime(daily_demos["date_only"])
        
        # Calculate a simple linear trend
        if not daily_demos.empty:
            import numpy as np
            x = np.arange(len(daily_demos))
            y = daily_demos["count"].values
            z = np.polyfit(x, y, 1)
            p = np.poly1d(z)
            daily_demos["trend"] = p(x)
            
            # Forecast next 30 days
            last_date = daily_demos["date_only"].max()
            forecast_dates = [last_date + pd.Timedelta(days=i) for i in range(1, 31)]
            forecast_x = np.arange(len(daily_demos), len(daily_demos) + 30)
            forecast_y = p(forecast_x)
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=daily_demos["date_only"], y=daily_demos["count"], name="Historical", mode="lines", line=dict(color="#00B4D8", width=2)))
            fig.add_trace(go.Scatter(x=daily_demos["date_only"], y=daily_demos["trend"], name="Trend", mode="lines", line=dict(color="#1B3A6B", dash="dash")))
            fig.add_trace(go.Scatter(x=forecast_dates, y=forecast_y, name="Forecast (30d)", mode="lines", line=dict(color="#F77F00", width=3)))
            
            fig = apply_common_layout(fig)
            fig.update_layout(xaxis_title="Date", yaxis_title="Demo Bookings", hovermode="x unified")
        else:
            fig = go.Figure()
            
        content = html.Div([
            html.Div(className="page-header", children=[
                html.Div("Predictive Analytics", className="page-title"),
                html.Div("Forecasting 'Schedule Demo' demand for the next 30 days.", className="page-subtitle")
            ]),
            html.Div(className="chart-container", children=[dcc.Graph(figure=fig, style={"height": "100%", "width": "100%"})])
        ], style={"height": "100%", "display": "flex", "flexDirection": "column"})

    return content, classes['/'], classes['/volume'], classes['/geographic'], classes['/services'], classes['/conversions'], classes['/forecast'], classes['/logs']


# Log Pagination Callback
PAGE_SIZE = 20

@app.callback(
    [Output('log-page', 'data'),
     Output('log-table-wrapper', 'children'),
     Output('log-page-info', 'children')],
    [Input('log-prev', 'n_clicks'),
     Input('log-next', 'n_clicks')],
    [State('log-page', 'data'),
     State('log-store', 'data')],
    prevent_initial_call=False
)
def paginate_logs(prev_clicks, next_clicks, current_page, stored_data):
    if stored_data is None:
        return 0, html.Div("No data"), ""

    total_rows = len(stored_data)
    total_pages = max(1, (total_rows + PAGE_SIZE - 1) // PAGE_SIZE)

    # Determine which button triggered
    ctx = callback_context
    if ctx.triggered and ctx.triggered[0]['prop_id'] == 'log-next.n_clicks':
        current_page = min(current_page + 1, total_pages - 1)
    elif ctx.triggered and ctx.triggered[0]['prop_id'] == 'log-prev.n_clicks':
        current_page = max(current_page - 1, 0)

    start = current_page * PAGE_SIZE
    end = min(start + PAGE_SIZE, total_rows)
    page_data = stored_data[start:end]

    columns = list(page_data[0].keys()) if page_data else []

    table = dash_table.DataTable(
        data=page_data,
        columns=[{"name": c.replace("_", " ").title(), "id": c} for c in columns],
        page_action='none',
        style_table={'overflowX': 'auto'},
        style_header={
            'backgroundColor': '#f8fafc',
            'fontWeight': '700',
            'borderBottom': '2px solid #E2E8F0',
            'textAlign': 'left',
            'padding': '14px 16px',
            'fontFamily': 'Inter, sans-serif',
            'fontSize': '12px',
            'textTransform': 'uppercase',
            'letterSpacing': '0.5px',
            'color': '#64748B'
        },
        style_cell={
            'textAlign': 'left',
            'padding': '13px 16px',
            'fontFamily': 'Inter, sans-serif',
            'fontSize': '13px',
            'borderBottom': '1px solid #f1f5f9',
            'color': '#1E293B'
        },
        style_data_conditional=[
            {'if': {'row_index': 'odd'}, 'backgroundColor': '#f8fafc'},
            {'if': {'filter_query': '{sc_status} >= 200 && {sc_status} < 300'},
             'color': '#16a34a', 'fontWeight': '600'},
            {'if': {'filter_query': '{sc_status} >= 300 && {sc_status} < 400'},
             'color': '#0284c7'},
            {'if': {'filter_query': '{sc_status} >= 400 && {sc_status} < 500'},
             'color': '#dc2626', 'fontWeight': '600'},
            {'if': {'filter_query': '{sc_status} >= 500'},
             'color': '#9333ea', 'fontWeight': '600'},
        ]
    )

    page_info = f"Showing rows {start + 1}–{end} of {total_rows:,}  |  Page {current_page + 1} of {total_pages}"
    return current_page, table, page_info


if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 8050))
    app.run(debug=False, host="0.0.0.0", port=port)
