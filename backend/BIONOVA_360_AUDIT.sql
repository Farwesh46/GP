/*
=============================================================================
BIONOVA AI - 360-DEGREE SYSTEM INTELLIGENCE & DATABASE AUDIT SUITE
=============================================================================
Description: Comprehensive SQL library covering the entire lifecycle of the 
             Scientific Literature Monitoring Platform.
Perspective: Developer, Database Administrator (DBA), and Business Analyst.
Database Engine: MySQL 8.0+
=============================================================================
*/

-- ##########################################################################
-- PERSPECTIVE 1: CORE INFRASTRUCTURE & SCHEMA VALIDATION (THE BASICS)
-- ##########################################################################

-- 1.1 List all tables to verify system migration completeness
SHOW TABLES;

-- 1.2 Verify column data types and constraints for the core 'papers' table
DESCRIBE papers;

-- 1.3 Check for any 'orphaned' alert preferences (records without valid users)
SELECT * FROM alert_preferences 
WHERE user_id NOT IN (SELECT id FROM users);

-- 1.4 Verify index health (ensure PMIDs and Emails are indexed for O(1) lookup)
SHOW INDEX FROM papers;
SHOW INDEX FROM users;


-- ##########################################################################
-- PERSPECTIVE 2: AUTHENTICATION & USER MANAGEMENT (SECURITY AUDIT)
-- ##########################################################################

-- 2.1 Total User distribution by Role (Basic vs Premium)
SELECT role, COUNT(*) as count 
FROM users 
GROUP BY role;

-- 2.2 Identify 'Super Users' (Admin/Consultant accounts)
SELECT email, full_name, created_at 
FROM users 
WHERE role = 'PREMIUM';

-- 2.3 Account activation rate (Detect dormant or inactive accounts)
SELECT 
    is_active, 
    COUNT(*) as total,
    ROUND(COUNT(*) / (SELECT COUNT(*) FROM users) * 100, 2) as percentage
FROM users 
GROUP BY is_active;


-- ##########################################################################
-- PERSPECTIVE 3: THE INTELLIGENCE PIPELINE (AI & DATA QUALITY)
-- ##########################################################################

-- 3.1 AI Processing Efficiency: How many papers have summaries?
SELECT 
    COUNT(*) as total_ingested,
    COUNT(ai_summary) as ai_analysed,
    (COUNT(*) - COUNT(ai_summary)) as pending_analysis
FROM papers;

-- 3.2 Clinical Relevance Filter Audit (Which therapeutic areas are trending?)
-- Note: Uses JSON_CONTAINS if therapeutic_areas are stored as JSON strings
SELECT 
    therapeutic_areas, 
    COUNT(*) as frequency
FROM alert_preferences
GROUP BY therapeutic_areas
ORDER BY frequency DESC;

-- 3.3 AI Confidence Distribution (Detecting 'Hallucinations' or Low-Quality Analysis)
SELECT 
    CASE 
        WHEN confidence_score >= 0.9 THEN 'High (90%+)'
        WHEN confidence_score >= 0.7 THEN 'Medium (70-89%)'
        ELSE 'Low (Below 70%)' 
    END as confidence_tier,
    COUNT(*) as count
FROM papers
GROUP BY confidence_tier;


-- ##########################################################################
-- PERSPECTIVE 4: NOTIFICATION & COMMUNICATION (ENGAGEMENT TRACKING)
-- ##########################################################################

-- 4.1 Email Delivery Velocity (How many alerts sent in the last 7 days?)
SELECT 
    DATE(sent_at) as send_date, 
    COUNT(*) as total_emails_sent
FROM notification_history
WHERE sent_at >= NOW() - INTERVAL 7 DAY
GROUP BY send_date
ORDER BY send_date DESC;

-- 4.2 Most Influential Research (Papers that triggered the most user alerts)
SELECT 
    p.pmid, 
    p.title, 
    COUNT(n.id) as notification_count
FROM papers p
JOIN notification_history n ON p.pmid = n.pmid
GROUP BY p.pmid, p.title
ORDER BY notification_count DESC
LIMIT 10;

-- 4.3 User Alert Frequency preferences (Daily vs Weekly vs Instant)
SELECT frequency, COUNT(*) as user_count
FROM alert_preferences
GROUP BY frequency;


-- ##########################################################################
-- PERSPECTIVE 5: BUSINESS INTELLIGENCE & ADVANCED ANALYTICS
-- ##########################################################################

-- 5.1 Average Time between Paper Publication and AI Summary Ingestion
-- (Measures System Latency/Freshness)
SELECT 
    ROUND(AVG(TIMESTAMPDIFF(HOUR, created_at, updated_at)), 2) as avg_processing_latency_hours
FROM papers;

-- 5.2 Subscription Growth Trend (Monthly Registration)
SELECT 
    DATE_FORMAT(created_at, '%Y-%m') as month, 
    COUNT(*) as registrations
FROM users
GROUP BY month
ORDER BY month ASC;

-- 5.3 Duplicate Prevention Audit (Check for unique constraint violations in code logic)
SELECT pmid, COUNT(*) as occurs
FROM papers
GROUP BY pmid
HAVING occurs > 1;


-- ##########################################################################
-- PERSPECTIVE 6: THE MASTER HEALTH DASHBOARD (360-DEGREE SNAPSHOT)
-- ##########################################################################

SELECT 
    -- User Stats
    (SELECT COUNT(*) FROM users) as total_platform_users,
    (SELECT COUNT(*) FROM users WHERE role = 'PREMIUM') as premium_converts,
    
    -- Knowledge Stats
    (SELECT COUNT(*) FROM papers) as total_knowledge_base,
    (SELECT COUNT(*) FROM papers WHERE is_relevant = 1) as high_value_studies,
    
    -- Engagement Stats
    (SELECT COUNT(*) FROM notification_history) as total_alerts_delivered,
    
    -- AI Performance
    (SELECT ROUND(AVG(confidence_score) * 100, 2) FROM papers WHERE confidence_score IS NOT NULL) as aggregate_ai_precision_pct,
    
    -- System Status
    CASE 
        WHEN (SELECT COUNT(*) FROM papers WHERE created_at >= NOW() - INTERVAL 1 DAY) > 0 THEN 'HEALTHY - ACTIVE INGESTION'
        ELSE 'WARNING - NO RECENT DATA'
    END as ingestion_health;

/*
=============================================================================
END OF DOCUMENTATION
=============================================================================
*/
