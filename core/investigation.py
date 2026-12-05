def investigate_incident(metrics, anomalies, cloud_health=None):

    """
    SENTINEL-X Multi-Factor Diagnostic Engine

    Analyses local infrastructure metrics and deployed cloud
    service health to identify likely root causes.

    Uses transparent, weighted diagnostic reasoning.
    Does not modify the real machine.
    """

    evidence = []
    hypotheses = []

    # ==============================================
    # 1. EXTRACT LOCAL METRICS
    # ==============================================

    cpu = float(metrics.get("cpu", 0))
    memory = float(metrics.get("memory", 0))
    disk = float(metrics.get("disk", 0))

    service_status = metrics.get(
        "service_status",
        "HEALTHY"
    )

    simulation_active = metrics.get(
        "simulation_active",
        service_status == "UNHEALTHY"
    )

    # ==============================================
    # 2. EXTRACT CLOUD HEALTH
    # ==============================================

    cloud_health = cloud_health or {}

    cloud_status = cloud_health.get(
        "status",
        "UNKNOWN"
    )

    cloud_http_status = cloud_health.get(
        "http_status"
    )

    cloud_response_time = cloud_health.get(
        "response_time_ms"
    )

    cloud_failed = (
        cloud_status == "UNHEALTHY"
        or cloud_http_status == 503
    )

    cloud_connection_problem = (
        not cloud_health.get("success", False)
        and not cloud_failed
        and cloud_status not in ("HEALTHY",)
    )

    # ==============================================
    # 3. IDENTIFY CLOUD FAILURE
    # ==============================================

    if cloud_failed:

        cloud_evidence = (
            "The deployed cloud test service is reporting "
            f"an unhealthy response. HTTP status: "
            f"{cloud_http_status}."
        )

        if cloud_response_time is not None:
            cloud_evidence += (
                f" Response time: {cloud_response_time} ms."
            )

        hypotheses.append({
            "cause": "Remote cloud test service failure",
            "score": 100,
            "evidence": cloud_evidence
        })

    elif cloud_connection_problem:

        hypotheses.append({
            "cause": "Cloud connectivity or configuration problem",
            "score": 60,
            "evidence": (
                "Cloud health monitoring could not confirm "
                "the actual service health. This does not "
                "necessarily mean the deployed service has failed."
            )
        })

    # ==============================================
    # 4. HEALTHY SYSTEM CHECK
    # ==============================================

    if not anomalies and not hypotheses:

        return {
            "root_cause": "No infrastructure anomaly detected.",

            "evidence": [
                "CPU utilization is within configured thresholds.",
                "Memory utilization is within configured thresholds.",
                "Disk utilization is within configured thresholds.",
                "Infrastructure service is healthy.",
                (
                    "Deployed cloud service is healthy."
                    if cloud_health.get("success")
                    else "Cloud service health has not been confirmed."
                )
            ],

            "recommendation": "Continue monitoring.",

            "severity": "HEALTHY",

            "confidence": 100,

            "contributing_factors": [],

            "analysis_method": "Multi-factor diagnostic reasoning",

            "data_source": (
                "LOCAL TELEMETRY AND CLOUD HEALTH"
                if cloud_health
                else (
                    "SIMULATED SCENARIO"
                    if simulation_active
                    else "LIVE SYSTEM TELEMETRY"
                )
            )
        }

    # ==============================================
    # 5. ANALYSE LOCAL INFRASTRUCTURE CONDITIONS
    # ==============================================

    if service_status == "UNHEALTHY":

        hypotheses.append({
            "cause": "Simulated infrastructure service failure",
            "score": 100,
            "evidence": (
                "The simulated local service is reporting "
                "an unhealthy state."
            )
        })

    if cpu >= 95:

        hypotheses.append({
            "cause": "Critical CPU resource exhaustion",
            "score": 95,
            "evidence": f"CPU utilization reached {cpu}%."
        })

    elif cpu >= 85:

        hypotheses.append({
            "cause": "High CPU resource utilization",
            "score": 80,
            "evidence": f"CPU utilization reached {cpu}%."
        })

    elif cpu >= 75:

        hypotheses.append({
            "cause": "Elevated CPU utilization",
            "score": 60,
            "evidence": f"CPU utilization reached {cpu}%."
        })

    if memory >= 95:

        hypotheses.append({
            "cause": "Critical memory pressure",
            "score": 95,
            "evidence": f"Memory utilization reached {memory}%."
        })

    elif memory >= 90:

        hypotheses.append({
            "cause": "High memory utilization",
            "score": 85,
            "evidence": f"Memory utilization reached {memory}%."
        })

    elif memory >= 80:

        hypotheses.append({
            "cause": "Elevated memory utilization",
            "score": 65,
            "evidence": f"Memory utilization reached {memory}%."
        })

    if disk >= 95:

        hypotheses.append({
            "cause": "Critical disk capacity pressure",
            "score": 95,
            "evidence": f"Disk utilization reached {disk}%."
        })

    elif disk >= 90:

        hypotheses.append({
            "cause": "High disk utilization",
            "score": 85,
            "evidence": f"Disk utilization reached {disk}%."
        })

    elif disk >= 80:

        hypotheses.append({
            "cause": "Elevated disk utilization",
            "score": 65,
            "evidence": f"Disk utilization reached {disk}%."
        })

    # ==============================================
    # 6. INCORPORATE ANOMALY EVIDENCE
    # ==============================================

    for anomaly in anomalies:

        metric_name = anomaly.get(
            "metric",
            "Unknown metric"
        )

        value = anomaly.get(
            "value",
            "Unknown"
        )

        severity = anomaly.get(
            "severity",
            "WARNING"
        )

        evidence.append(
            f"{metric_name}: {value} | Severity: {severity}"
        )

    # ==============================================
    # 7. HANDLE UNKNOWN DIAGNOSTIC CONDITIONS
    # ==============================================

    if not hypotheses:

        hypotheses.append({
            "cause": "Unclassified infrastructure anomaly",
            "score": 50,
            "evidence": (
                "An anomaly was detected, but no specific "
                "resource threshold explains it."
            )
        })

    # ==============================================
    # 8. RANK ROOT CAUSE HYPOTHESES
    # ==============================================

    hypotheses.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    primary_hypothesis = hypotheses[0]

    root_cause = primary_hypothesis["cause"]

    confidence = primary_hypothesis["score"]

    # ==============================================
    # 9. BUILD SUPPORTING EVIDENCE
    # ==============================================

    evidence.insert(
        0,
        primary_hypothesis["evidence"]
    )

    if len(hypotheses) > 1:

        for hypothesis in hypotheses[1:]:

            evidence.append(
                f"Additional contributing factor: "
                f"{hypothesis['cause']}"
            )

    # ==============================================
    # 10. DETERMINE INCIDENT SEVERITY
    # ==============================================

    critical = any(
        item.get("severity") == "CRITICAL"
        for item in anomalies
    )

    if critical or confidence >= 90:

        severity = "CRITICAL"

    else:

        severity = "WARNING"

    # ==============================================
    # 11. RECOMMEND SAFE ACTION
    # ==============================================

    if cloud_failed:

        recommendation = (
            "Investigate the deployed cloud test service failure. "
            "Use the controlled cloud recovery workflow only "
            "after explicit administrator approval. "
            "Verify the service health after recovery."
        )

    elif cloud_connection_problem and not (
        service_status == "UNHEALTHY"
    ):

        recommendation = (
            "Investigate cloud connectivity and configuration. "
            "Confirm that the deployed service is reachable "
            "before attempting recovery."
        )

    elif service_status == "UNHEALTHY":

        recommendation = (
            "Investigate the simulated local service failure. "
            "Perform recovery only after explicit administrator approval."
        )

    elif cpu >= 85 and memory >= 80:

        recommendation = (
            "Investigate CPU-intensive and memory-intensive workloads. "
            "Review resource consumption before taking action."
        )

    elif cpu >= 85:

        recommendation = (
            "Review CPU-intensive processes and investigate "
            "unusual workload activity."
        )

    elif memory >= 90:

        recommendation = (
            "Investigate memory-intensive processes and "
            "review memory consumption."
        )

    elif disk >= 90:

        recommendation = (
            "Review disk usage and identify storage pressure. "
            "Do not automatically delete files."
        )

    else:

        recommendation = (
            "Investigate the affected infrastructure resources "
            "and continue monitoring."
        )

    # ==============================================
    # 12. DETERMINE DATA SOURCE
    # ==============================================

    if cloud_failed or cloud_connection_problem:

        data_source = "LOCAL TELEMETRY AND CLOUD HEALTH"

    elif simulation_active:

        data_source = "SIMULATED SCENARIO"

    else:

        data_source = "LIVE SYSTEM TELEMETRY"

    # ==============================================
    # 13. RETURN DIAGNOSTIC REPORT
    # ==============================================

    return {

        "root_cause": root_cause,

        "evidence": evidence,

        "recommendation": recommendation,

        "severity": severity,

        "confidence": confidence,

        "contributing_factors": [
            hypothesis["cause"]
            for hypothesis in hypotheses
        ],

        "analysis_method": "Multi-factor diagnostic reasoning",

        "data_source": data_source
    }