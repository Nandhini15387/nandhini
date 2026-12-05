import streamlit as st
import pandas as pd
from datetime import datetime
from pathlib import Path

from streamlit_autorefresh import st_autorefresh

from core.monitoring import collect_metrics
from core.anomaly_detection import detect_anomalies
from core.investigation import investigate_incident
from core.recovery import execute_recovery
from core.verification import verify_recovery
from core.simulator import (
    inject_failure,
    reset_simulation,
    get_simulation_state
)
from core.incident_manager import create_incident
from core.cloud_monitoring import (
    get_cloud_health,
    inject_cloud_failure,
    recover_cloud_service,
    verify_cloud_recovery
)

from database.db_manager import initialize_database, get_incidents

from components.metrics import display_metrics
from components.charts import display_charts
from components.alerts import display_alerts


# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="SENTINEL-X | Obsidian Authority",
    page_icon="⬛",
    layout="wide",
    initial_sidebar_state="expanded"
)

css_path = Path(__file__).parent / "assets" / "style.css"

if css_path.exists():
    with open(css_path, encoding="utf-8") as css_file:
        st.markdown(
            f"<style>{css_file.read()}</style>",
            unsafe_allow_html=True
        )

initialize_database()


# =====================================================
# SESSION STATE
# =====================================================

defaults = {
    "history": [],
    "investigation": None,
    "last_incident": None,
    "recovery_message": None,
    "recovery_approved": False,

    "cloud_action_message": None,
    "cloud_action_success": None,
    "cloud_action_type": None,
    "cloud_verification": None,

    "cloud_failure_approved": False,
    "cloud_recovery_approved": False,

    # Cloud incident tracking
    "cloud_incident_metrics": None,
    "cloud_incident_investigation": None,
    "cloud_incident_health": None,
    "cloud_incident_logged": False
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =====================================================
# CLOUD CONTROL CALLBACKS
# =====================================================

def handle_cloud_failure():

    approved = st.session_state.cloud_failure_approved

    if not approved:

        st.session_state.cloud_action_message = (
            "Cloud failure simulation requires explicit approval."
        )

        st.session_state.cloud_action_success = False
        st.session_state.cloud_action_type = "FAILURE"

    else:

        result = inject_cloud_failure(approved=True)

        st.session_state.cloud_action_message = result["message"]
        st.session_state.cloud_action_success = result["success"]
        st.session_state.cloud_action_type = "FAILURE"

        st.session_state.cloud_verification = None

    # Reset approval after the operation.
    st.session_state.cloud_failure_approved = False


def handle_cloud_recovery():

    approved = st.session_state.cloud_recovery_approved

    if not approved:

        st.session_state.cloud_action_message = (
            "Cloud recovery requires explicit approval."
        )

        st.session_state.cloud_action_success = False
        st.session_state.cloud_action_type = "RECOVERY"

    elif (
        not st.session_state.cloud_incident_metrics
        or not st.session_state.cloud_incident_investigation
        or not st.session_state.cloud_incident_health
    ):

        st.session_state.cloud_action_message = (
            "Investigate the cloud incident before recovery."
        )

        st.session_state.cloud_action_success = False
        st.session_state.cloud_action_type = "RECOVERY"

    elif st.session_state.cloud_incident_logged:

        st.session_state.cloud_action_message = (
            "This cloud incident has already been recorded."
        )

        st.session_state.cloud_action_success = False
        st.session_state.cloud_action_type = "RECOVERY"

    else:

        # Execute authorized cloud recovery.
        recovery_result = recover_cloud_service(
            approved=True
        )

        st.session_state.cloud_action_message = (
            recovery_result["message"]
        )

        st.session_state.cloud_action_success = (
            recovery_result["success"]
        )

        st.session_state.cloud_action_type = "RECOVERY"

        # Verify the cloud service after the recovery attempt.
        verification = verify_cloud_recovery()

        st.session_state.cloud_verification = verification

        # Preserve the original incident information.
        original_metrics = (
            st.session_state.cloud_incident_metrics
        )

        original_investigation = (
            st.session_state.cloud_incident_investigation
        )

        original_health = (
            st.session_state.cloud_incident_health
        )

        # Record the cloud incident and recovery outcome.
        try:

            incident = create_incident(
                original_metrics,
                original_investigation,
                recovery_result,
                verification,
                incident_source="CLOUD",
                cloud_health=original_health,
                cloud_recovery=recovery_result
            )

            st.session_state.last_incident = incident
            st.session_state.cloud_incident_logged = True

        except Exception as error:

            st.session_state.cloud_action_message = (
                "Cloud recovery completed, but incident logging failed: "
                + str(error)
            )

            st.session_state.cloud_action_success = False


    # Reset approval after the operation.
    st.session_state.cloud_recovery_approved = False

# =====================================================
# AUTOMATIC MONITORING REFRESH
# =====================================================

st_autorefresh(
    interval=5000,
    limit=None,
    key="sentinel_x_auto_refresh"
)


# =====================================================
# CLOUD HEALTH MONITORING
# =====================================================

# Read-only health request to the deployed Render service.
# No cloud modification occurs during health monitoring.

cloud_health = get_cloud_health()


# =====================================================
# HEADER
# =====================================================

st.markdown(
    """
    <div class="top-line">
        <span class="top-line-left">
            SENTINEL-X <span class="separator">/</span> OPERATIONS INTELLIGENCE
        </span>
        <span class="top-line-right">
            AUTONOMOUS INFRASTRUCTURE SYSTEM
        </span>
    </div>
    """,
    unsafe_allow_html=True
)

st.html("""
<div class="hero-section">
    <div class="hero-left">
        <div class="eyebrow">
            <span class="eyebrow-dot"></span>
            INTELLIGENCE • MONITORING • RESPONSE
        </div>
        <h1 class="hero-title">
            SENTINEL<span class="hero-x">X</span>
        </h1>
        <div class="hero-subtitle">
            OBSIDIAN AUTHORITY
        </div>
        <p class="hero-description">
            An intelligent infrastructure operations system
            engineered to detect anomalies, investigate failures
            and orchestrate controlled recovery.
        </p>
    </div>
    <div class="hero-right">
        <div class="hero-symbol">X</div>
        <div class="hero-symbol-caption">
            SYSTEM INTELLIGENCE
        </div>
        <div class="hero-symbol-line"></div>
        <div class="hero-symbol-number">
            01 / SENTINEL CORE
        </div>
    </div>
</div>
""")


# =====================================================
# SIDEBAR
# =====================================================

with st.sidebar:

    st.markdown(
        """
        <div class="sidebar-brand">
            <div class="sidebar-brand-icon">X</div>
            <div>
                <div class="sidebar-brand-title">SENTINEL-X</div>
                <div class="sidebar-brand-caption">COMMAND INTERFACE</div>
            </div>
        </div>

        <div class="sidebar-divider"></div>

        <div class="sidebar-section-label">SYSTEM CONTROL</div>
        """,
        unsafe_allow_html=True
    )

    st.success("MONITORING ACTIVE")

    # -------------------------------------------------
    # LOCAL SIMULATION CONTROLS
    # -------------------------------------------------

    st.markdown(
        '<div class="sidebar-section-label">LOCAL SIMULATION</div>',
        unsafe_allow_html=True
    )

    st.caption(
        "Controlled local simulation. "
        "Actual laptop services remain untouched."
    )

    if st.button(
        "INJECT TEST FAILURE",
        use_container_width=True
    ):

        inject_failure()

        st.session_state.investigation = None
        st.session_state.recovery_message = None
        st.session_state.last_incident = None
        st.session_state.recovery_approved = False

        st.rerun()

    if st.button(
        "RESET SIMULATION",
        use_container_width=True
    ):

        reset_simulation()

        st.session_state.investigation = None
        st.session_state.recovery_message = None
        st.session_state.last_incident = None
        st.session_state.recovery_approved = False

        st.rerun()

    simulation = get_simulation_state()

    st.markdown(
        '<div class="sidebar-section-label">LOCAL SERVICE STATUS</div>',
        unsafe_allow_html=True
    )

    if simulation["failed"]:
        st.error("SERVICE UNHEALTHY")
    else:
        st.success("SERVICE OPERATIONAL")

    # -------------------------------------------------
    # CLOUD SIMULATION CONTROLS
    # -------------------------------------------------

    st.markdown(
        '<div class="sidebar-divider"></div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="sidebar-section-label">CLOUD CONTROL</div>',
        unsafe_allow_html=True
    )

    st.caption(
        "Controls apply only to the deployed "
        "SENTINEL-X cloud test service."
    )

    st.checkbox(
        "I approve cloud failure simulation.",
        key="cloud_failure_approved"
    )

    st.button(
        "INJECT CLOUD FAILURE",
        use_container_width=True,
        on_click=handle_cloud_failure
    )

    st.checkbox(
        "I authorize cloud service recovery.",
        key="cloud_recovery_approved"
    )

    st.button(
        "RECOVER CLOUD SERVICE",
        use_container_width=True,
        on_click=handle_cloud_recovery
    )

    # -------------------------------------------------
    # SECURITY INFORMATION
    # -------------------------------------------------

    st.markdown(
        """
        <div class="sidebar-bottom">
            <div class="sidebar-divider"></div>
            <div class="sidebar-footer-title">SECURITY PROTOCOL</div>
            <div class="sidebar-footer-text">
                Read-only system monitoring.<br>
                Recovery requires authorization.<br>
                Simulation-only modifications.
            </div>
            <div class="sidebar-version">SENTINEL-X • PROTOTYPE 01</div>
        </div>
        """,
        unsafe_allow_html=True
    )


# =====================================================
# SYSTEM STATUS STRIP
# =====================================================

simulation = get_simulation_state()

if simulation["failed"]:
    system_status = "DEGRADED"
    status_class = "status-critical"
else:
    system_status = "OPERATIONAL"
    status_class = "status-healthy"

st.html(f"""
<div class="status-strip">
    <div class="status-strip-item">
        <span class="status-label">LOCAL SYSTEM</span>
        <span class="{status_class}">
            <span class="status-dot"></span>
            {system_status}
        </span>
    </div>
    <div class="status-strip-item">
        <span class="status-label">ENVIRONMENT</span>
        <span class="status-value">LOCAL + CLOUD</span>
    </div>
    <div class="status-strip-item">
        <span class="status-label">CONTROL MODE</span>
        <span class="status-value">APPROVAL REQUIRED</span>
    </div>
    <div class="status-strip-item">
        <span class="status-label">DATA MODE</span>
        <span class="status-value">
            {"SIMULATION ACTIVE" if simulation["failed"] else "LIVE TELEMETRY"}
        </span>
    </div>
</div>
""")


# =====================================================
# CLOUD INFRASTRUCTURE INTELLIGENCE
# =====================================================

st.markdown(
    '<div class="major-divider"></div>',
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="section-heading">
        <div class="section-index">00</div>
        <div>
            <div class="section-title">Cloud Infrastructure Intelligence</div>
            <div class="section-description">
                REMOTE SERVICE HEALTH AND CONNECTIVITY MONITORING
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

cloud_col1, cloud_col2, cloud_col3 = st.columns(3)

with cloud_col1:

    st.markdown("#### CLOUD SERVICE STATUS")

    if cloud_health["success"]:

        st.success("CLOUD SERVICE HEALTHY")

    elif cloud_health["status"] == "UNHEALTHY":

        st.error("CLOUD SERVICE UNHEALTHY")

    else:

        st.warning(cloud_health["status"])

with cloud_col2:

    st.markdown("#### RESPONSE TIME")

    response_time = cloud_health.get("response_time_ms")

    if response_time is not None:

        st.metric(
            label="CLOUD LATENCY",
            value=f"{response_time} ms"
        )

    else:

        st.metric(
            label="CLOUD LATENCY",
            value="N/A"
        )

with cloud_col3:

    st.markdown("#### HTTP STATUS")

    http_status = cloud_health.get("http_status")

    st.metric(
        label="HTTP RESPONSE",
        value=str(http_status) if http_status else "N/A"
    )

if cloud_health["success"]:

    st.success(
        "REMOTE CLOUD MONITORING ACTIVE — "
        "The deployed SENTINEL-X cloud test service is responding."
    )

else:

    st.warning(
        f"CLOUD CONNECTION INFORMATION: {cloud_health['message']}"
    )

# Display the last cloud operation.
if st.session_state.cloud_action_message:

    if st.session_state.cloud_action_success:

        st.success(
            f"CLOUD {st.session_state.cloud_action_type}: "
            f"{st.session_state.cloud_action_message}"
        )

    else:

        st.error(
            f"CLOUD {st.session_state.cloud_action_type}: "
            f"{st.session_state.cloud_action_message}"
        )

# Display cloud recovery verification.
if st.session_state.cloud_verification:

    verification = st.session_state.cloud_verification

    if verification["verified"]:

        st.success(
            "CLOUD RECOVERY VERIFIED — "
            "The remote service is HEALTHY."
        )

    else:

        st.error(
            "CLOUD RECOVERY VERIFICATION FAILED — "
            f"{verification['message']}"
        )

st.caption(
    "Cloud health is checked automatically every five seconds. "
    "Cloud controls affect only the deployed test service."
)


# =====================================================
# INFRASTRUCTURE MONITORING
# =====================================================

st.markdown(
    '<div class="major-divider"></div>',
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="section-heading">
        <div class="section-index">01</div>
        <div>
            <div class="section-title">Infrastructure Overview</div>
            <div class="section-description">
                LIVE SYSTEM TELEMETRY AND RESOURCE INTELLIGENCE
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

metrics = collect_metrics()

metrics["timestamp"] = datetime.now().strftime("%H:%M:%S")

st.session_state.history.append(metrics)

st.session_state.history = st.session_state.history[-30:]


# =====================================================
# REAL LAPTOP TELEMETRY
# =====================================================

st.markdown(
    "### LIVE TELEMETRY — ACTUAL MACHINE READINGS"
)

st.caption(
    "These readings are collected directly from your laptop "
    "using read-only system monitoring."
)

real_col1, real_col2, real_col3 = st.columns(3)

with real_col1:

    st.metric(
        label="ACTUAL CPU USAGE",
        value=f"{metrics['real_cpu']:.2f}%"
    )

with real_col2:

    st.metric(
        label="ACTUAL MEMORY USAGE",
        value=f"{metrics['real_memory']:.2f}%"
    )

with real_col3:

    st.metric(
        label="ACTUAL DISK USAGE",
        value=f"{metrics['real_disk']:.2f}%"
    )


# =====================================================
# DATA SOURCE TRANSPARENCY
# =====================================================

if metrics["simulation_active"]:

    st.warning(
        "SIMULATED INCIDENT ACTIVE — "
        "Scenario CPU and memory values are artificially elevated "
        "for demonstration. Actual laptop readings remain real."
    )

else:

    st.success(
        "LIVE MONITORING MODE — "
        "No simulated local failure is currently active."
    )


# =====================================================
# SCENARIO METRICS
# =====================================================

st.markdown("### INCIDENT ANALYSIS METRICS")

st.caption(
    "These values are used by the anomaly detection engine. "
    "During a simulated incident, CPU and memory scenario values "
    "may differ from actual machine readings."
)

display_metrics(metrics)

st.markdown(
    f"""
    <div class="last-updated">
        LAST TELEMETRY UPDATE
        <span>{datetime.now().strftime('%d %B %Y • %H:%M:%S')}</span>
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subsection-heading">RESOURCE INTELLIGENCE — SCENARIO DATA</div>',
    unsafe_allow_html=True
)

display_charts(st.session_state.history)


# =====================================================
# ANOMALY DETECTION
# =====================================================

st.markdown(
    '<div class="major-divider"></div>',
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="section-heading">
        <div class="section-index">02</div>
        <div>
            <div class="section-title">Threat & Anomaly Intelligence</div>
            <div class="section-description">
                CONTINUOUS RESOURCE ANALYSIS AND EXCEPTION DETECTION
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

anomalies = detect_anomalies(
    metrics,
    st.session_state.history,
    cloud_health
)

predictive_warnings = [
    item for item in anomalies
    if "Prediction" in item.get("metric", "")
]

current_anomalies = [
    item for item in anomalies
    if "Prediction" not in item.get("metric", "")
]


# =====================================================
# CURRENT ANOMALY DISPLAY
# =====================================================

st.markdown("### CURRENT ANOMALY DETECTION")

if current_anomalies:

    st.markdown(
        f"""
        <div class="alert-summary alert-summary-critical">
            <div class="alert-summary-number">
                {len(current_anomalies):02d}
            </div>
            <div>
                <div class="alert-summary-title">
                    CURRENT ANOMALIES DETECTED
                </div>
                <div class="alert-summary-description">
                    Infrastructure exceptions require investigation.
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    display_alerts(current_anomalies)

else:

    st.markdown(
        """
        <div class="alert-summary alert-summary-healthy">
            <div class="alert-summary-number">00</div>
            <div>
                <div class="alert-summary-title">
                    NO CURRENT ANOMALIES
                </div>
                <div class="alert-summary-description">
                    No configured resource thresholds are currently breached.
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


# =====================================================
# PREDICTIVE FAILURE INTELLIGENCE
# =====================================================

st.markdown(
    '<div class="major-divider"></div>',
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="section-heading">
        <div class="section-index">03</div>
        <div>
            <div class="section-title">
                Early Warning Intelligence
            </div>
            <div class="section-description">
                RESOURCE TREND ANALYSIS AND PREDICTIVE RISK DETECTION
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="investigation-intro">
        SENTINEL-X examines recent resource readings to identify
        sustained upward trends and highlight potential infrastructure
        risks before configured critical thresholds are reached.
    </div>
    """,
    unsafe_allow_html=True
)

prediction_col1, prediction_col2 = st.columns(2)

with prediction_col1:

    st.metric(
        label="PREDICTIVE WARNINGS",
        value=f"{len(predictive_warnings):02d}"
    )

with prediction_col2:

    st.metric(
        label="READINGS ANALYSED",
        value=len(st.session_state.history)
    )

if predictive_warnings:

    st.warning(
        "EARLY WARNING — Potential resource risks identified. "
        "These are trend-based estimates, not confirmed failures."
    )

    for warning in predictive_warnings:

        with st.container(border=True):

            warning_col1, warning_col2 = st.columns([2, 1])

            with warning_col1:

                st.markdown(
                    f"#### {warning['metric']}"
                )

                st.write(warning["message"])

            with warning_col2:

                st.metric(
                    label="LATEST READING",
                    value=f"{warning['value']:.2f}%"
                )

            st.caption(
                "STATUS: PREDICTIVE WARNING — INVESTIGATION RECOMMENDED"
            )

else:

    if len(st.session_state.history) < 4:

        st.info(
            "PREDICTIVE ENGINE INITIALIZING — "
            "At least four telemetry readings are required "
            "before trend analysis can generate early warnings."
        )

    else:

        st.success(
            "NO PREDICTIVE RESOURCE RISKS DETECTED — "
            "No qualifying sustained upward trend was identified "
            "in the available readings."
        )

st.caption(
    "Method: Explainable trend-based analysis. "
    "Predictions require sufficient historical readings and "
    "do not guarantee that a failure will occur."
)


# =====================================================
# ROOT CAUSE INVESTIGATION
# =====================================================

st.markdown(
    '<div class="major-divider"></div>',
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="section-heading">
        <div class="section-index">04</div>
        <div>
            <div class="section-title">Root Cause Intelligence</div>
            <div class="section-description">
                INCIDENT INVESTIGATION AND DIAGNOSTIC ANALYSIS
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="investigation-intro">
        Investigate infrastructure anomalies and identify their
        likely causes using the current diagnostic engine.
    </div>
    """,
    unsafe_allow_html=True
)

if st.button(
    "INITIATE INVESTIGATION",
    type="primary",
    use_container_width=True,
    key="initiate_investigation"
):

    try:

        st.session_state.investigation = investigate_incident(
            metrics,
            current_anomalies,
            cloud_health
        )

        # Preserve original cloud incident details.
        if (
            cloud_health.get("status") == "UNHEALTHY"
            or cloud_health.get("http_status") == 503
        ):

            st.session_state.cloud_incident_metrics = dict(metrics)

            st.session_state.cloud_incident_investigation = dict(
                st.session_state.investigation
            )

            st.session_state.cloud_incident_health = dict(cloud_health)

            st.session_state.cloud_incident_logged = False

        st.session_state.recovery_message = None
        st.session_state.last_incident = None
        st.session_state.recovery_approved = False

        st.success("Investigation completed successfully.")

        st.rerun()

    except Exception as error:

        st.error("Investigation failed.")
        st.exception(error)

        st.session_state.recovery_message = None
        st.session_state.last_incident = None
        st.session_state.recovery_approved = False


if st.session_state.investigation:

    investigation = st.session_state.investigation

    st.markdown(
        """
        <div class="result-label">
            DIAGNOSTIC REPORT / INVESTIGATION COMPLETE
        </div>
        """,
        unsafe_allow_html=True
    )

    left, right = st.columns([1.5, 1])

    with left:

        st.markdown("#### LIKELY ROOT CAUSE")

        st.info(investigation["root_cause"])

        st.markdown("#### SUPPORTING EVIDENCE")

        for index, evidence in enumerate(
            investigation["evidence"],
            start=1
        ):

            st.markdown(
                f"""
                <div class="evidence-item">
                    <span class="evidence-number">{index:02d}</span>
                    <span>{evidence}</span>
                </div>
                """,
                unsafe_allow_html=True
            )

    with right:

        st.markdown("#### INCIDENT SEVERITY")

        severity = str(investigation["severity"]).upper()

        if severity == "HEALTHY":
            st.success(severity)

        elif severity in ["CRITICAL", "HIGH"]:
            st.error(severity)

        else:
            st.warning(severity)

        st.markdown("#### RECOMMENDED ACTION")

        st.success(investigation["recommendation"])


    # =================================================
    # APPROVAL AND CONTROLLED LOCAL RECOVERY
    # =================================================

    st.markdown(
        '<div class="major-divider"></div>',
        unsafe_allow_html=True
    )

    st.markdown(
        """
        <div class="section-heading">
            <div class="section-index">05</div>
            <div>
                <div class="section-title">Controlled Recovery</div>
                <div class="section-description">
                    AUTHORIZATION-GATED SIMULATED SELF-HEALING
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    if severity != "HEALTHY":

        st.markdown(
            """
            <div class="approval-panel">
                <div class="approval-panel-title">
                    AUTHORIZATION REQUIRED
                </div>
                <div class="approval-panel-description">
                    The recovery operation is restricted to the
                    SENTINEL-X simulation environment. It will not
                    restart, terminate or modify real system services.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        approved = st.checkbox(
            "I authorize the simulated recovery operation.",
            key="recovery_approved"
        )

        if st.button(
            "EXECUTE AUTHORIZED RECOVERY",
            type="primary",
            use_container_width=True
        ):

            if approved:

                recovery_result = execute_recovery(
                    approved=True
                )

                st.session_state.recovery_message = recovery_result

                if recovery_result["success"]:

                    verification = verify_recovery()

                    incident = create_incident(
                        metrics,
                        investigation,
                        recovery_result,
                        verification
                    )

                    st.session_state.last_incident = incident

                st.rerun()

            else:

                st.error(
                    "Authorization denied. "
                    "Please approve the simulated recovery first."
                )

    else:

        st.success(
            "System is healthy. No recovery operation is required."
        )


# =====================================================
# RECOVERY VERIFICATION
# =====================================================

if st.session_state.recovery_message:

    st.markdown(
        '<div class="major-divider"></div>',
        unsafe_allow_html=True
    )

    st.markdown(
        """
        <div class="section-heading">
            <div class="section-index">06</div>
            <div>
                <div class="section-title">Recovery Verification</div>
                <div class="section-description">
                    POST-RECOVERY VALIDATION AND SERVICE CONFIRMATION
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    result = st.session_state.recovery_message

    if result["success"]:
        st.success(result["message"])
    else:
        st.error(result["message"])

    if st.session_state.last_incident:

        verification = st.session_state.last_incident["verification"]

        if verification["verified"]:
            st.success("RECOVERY VERIFICATION: SUCCESS")
        else:
            st.error("RECOVERY VERIFICATION: FAILED")

        st.write(verification["message"])


# =====================================================
# INCIDENT ARCHIVE
# =====================================================

st.markdown(
    '<div class="major-divider"></div>',
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="section-heading">
        <div class="section-index">07</div>
        <div>
            <div class="section-title">Incident Intelligence Archive</div>
            <div class="section-description">
                HISTORICAL INCIDENT RECORDS AND RECOVERY OPERATIONS
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

incidents = get_incidents()

if incidents:

    incident_df = pd.DataFrame(incidents)

    st.dataframe(
        incident_df,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        f"{len(incidents)} recorded incident(s) available."
    )

else:

    st.markdown(
        """
        <div class="empty-state">
            <div class="empty-state-symbol">X</div>
            <div class="empty-state-title">NO INCIDENT RECORDS</div>
            <div class="empty-state-description">
                Incident intelligence will appear here
                when an incident is recorded.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


# =====================================================
# FOOTER
# =====================================================

st.html("""
<div class="footer-container">
    <div class="footer-brand">
        SENTINEL<span>X</span>
    </div>
    <div class="footer-tagline">
        DON'T JUST DETECT FAILURES.
        PREDICT. DIAGNOSE. HEAL. LEARN.
    </div>
    <div class="footer-bottom">
        <span>
            AUTONOMOUS INFRASTRUCTURE OPERATIONS SYSTEM
        </span>
        <span>OBSIDIAN AUTHORITY • 2026</span>
    </div>
</div>
""")