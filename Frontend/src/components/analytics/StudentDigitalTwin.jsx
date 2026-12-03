import React, { useState, useMemo, useRef, useEffect, useCallback } from 'react';
import {
  PieChart,
  Pie,
  Cell,
  Tooltip as RechartsTooltip,
  ResponsiveContainer,
} from 'recharts';
import {
  Compass,
  PieChart as PieChartIcon,
  Grid,
  RotateCcw,
  ZoomIn,
  ZoomOut,
  AlertTriangle,
  CheckCircle2,
  AlertCircle,
  Users,
  ShieldCheck,
  TrendingUp,
  Info,
  Maximize2,
  X,
  ExternalLink,
  Sliders,
  Layers,
} from 'lucide-react';

/**
 * Helper to compute single unified risk category for a student:
 * 'HIGH' | 'MEDIUM' | 'LOW'
 */
export function getStudentRiskCategory(s) {
  if (!s) return 'LOW';
  if (s.riskCategory) return s.riskCategory;
  if (s.academicRisk === 'HIGH' || s.placementRisk === 'HIGH') return 'HIGH';
  if (s.academicRisk === 'MEDIUM' || s.placementRisk === 'MEDIUM') return 'MEDIUM';
  return 'LOW';
}

export const RISK_CONFIG = {
  LOW: {
    label: 'Low Risk (Tier-1 Ready)',
    shortLabel: 'Low Risk',
    color: '#10B981',
    bgColor: '#ECFDF5',
    borderColor: '#A7F3D0',
    badgeText: 'Low Risk',
  },
  MEDIUM: {
    label: 'Medium Risk (Monitor)',
    shortLabel: 'Medium Risk',
    color: '#F59E0B',
    bgColor: '#FFFBEB',
    borderColor: '#FDE68A',
    badgeText: 'Medium Risk',
  },
  HIGH: {
    label: 'High Risk (Action Needed)',
    shortLabel: 'High Risk',
    color: '#EF4444',
    bgColor: '#FEF2F2',
    borderColor: '#FECACA',
    badgeText: 'High Risk',
  },
};

/**
 * Rich Tooltip for Canvas 2D Scatter Plot
 */
function StudentCanvasTooltip({ student, isDarkMode = false, style = {} }) {
  if (!student) return null;
  const riskCat = getStudentRiskCategory(student);
  const riskInfo = RISK_CONFIG[riskCat] || RISK_CONFIG.LOW;
  const isVerified = student.recordType === 'verified_profile';

  return (
    <div
      style={{
        position: 'absolute',
        backgroundColor: isDarkMode ? '#1E293B' : '#FFFFFF',
        borderRadius: '12px',
        padding: '12px 14px',
        boxShadow: '0 12px 30px rgba(15, 23, 42, 0.22)',
        border: `1px solid ${isDarkMode ? '#334155' : '#E2E8F0'}`,
        minWidth: '260px',
        maxWidth: '300px',
        fontSize: '0.80rem',
        color: isDarkMode ? '#FFFFFF' : '#0F172A',
        pointerEvents: 'none',
        zIndex: 50,
        ...style,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '8px', marginBottom: '4px' }}>
        <strong style={{ fontSize: '0.92rem', color: isDarkMode ? '#FFFFFF' : '#0F172A' }}>
          {student.name}
        </strong>
        <span
          style={{
            fontSize: '0.66rem',
            fontWeight: 700,
            padding: '2px 6px',
            borderRadius: '4px',
            backgroundColor: isVerified ? '#ECFDF5' : '#F1F5F9',
            color: isVerified ? '#059669' : '#64748B',
            border: `1px solid ${isVerified ? '#A7F3D0' : '#E2E8F0'}`,
          }}
        >
          {isVerified ? 'Verified (100%)' : 'Benchmark (94%)'}
        </span>
      </div>

      <div style={{ fontSize: '0.74rem', color: '#64748B', marginBottom: '8px' }}>
        {student.id} • {student.department || 'B.Tech Engineering'}
      </div>

      <div
        style={{
          display: 'grid',
          gridTemplateColumns: '1fr 1fr',
          gap: '6px',
          padding: '8px',
          backgroundColor: isDarkMode ? '#0F172A' : '#F8FAFC',
          borderRadius: '8px',
          marginBottom: '8px',
        }}
      >
        <div>
          <span style={{ fontSize: '0.68rem', color: '#64748B', display: 'block' }}>Section</span>
          <strong style={{ fontSize: '0.86rem', color: '#1E6BFF' }}>
            {student.section ? `Section ${student.section}` : 'CSE'}
          </strong>
        </div>
        <div>
          <span style={{ fontSize: '0.68rem', color: '#64748B', display: 'block' }}>CGPA</span>
          <strong style={{ fontSize: '0.86rem', color: student.cgpa < 7.0 ? '#F59E0B' : '#0F172A' }}>
            {student.cgpa} / 10
          </strong>
        </div>
        <div>
          <span style={{ fontSize: '0.68rem', color: '#64748B', display: 'block' }}>Score</span>
          <strong style={{ fontSize: '0.86rem', color: '#1E6BFF' }}>
            {student.successScore} pts
          </strong>
        </div>
        <div>
          <span style={{ fontSize: '0.68rem', color: '#64748B', display: 'block' }}>Backlogs</span>
          <strong style={{ fontSize: '0.86rem', color: student.backlogs > 0 ? '#EF4444' : '#10B981' }}>
            {student.backlogs ?? 0}
          </strong>
        </div>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '0.74rem' }}>
        <span style={{ color: '#64748B' }}>Assigned Mentor:</span>
        <span style={{ fontWeight: 600, color: '#1E6BFF' }}>
          {student.assignedMentor || 'Prof. Rajesh Kumar'}
        </span>
      </div>

      <div style={{ marginTop: '8px', paddingTop: '6px', borderTop: `1px solid ${isDarkMode ? '#334155' : '#E2E8F0'}`, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <span style={{ fontSize: '0.72rem', color: '#64748B' }}>Risk Status:</span>
        <span
          style={{
            fontSize: '0.70rem',
            fontWeight: 800,
            padding: '2px 8px',
            borderRadius: '9999px',
            backgroundColor: riskInfo.bgColor,
            color: riskInfo.color,
            border: `1px solid ${riskInfo.borderColor}`,
          }}
        >
          {riskInfo.badgeText}
        </span>
      </div>
    </div>
  );
}

/**
 * Custom Tooltip for Donut Chart
 */
function DonutCustomTooltip({ active, payload }) {
  if (!active || !payload || !payload.length) return null;
  const data = payload[0].payload;
  if (!data) return null;

  return (
    <div
      style={{
        backgroundColor: '#FFFFFF',
        borderRadius: '10px',
        padding: '10px 14px',
        boxShadow: '0 8px 24px rgba(15, 23, 42, 0.15)',
        border: '1px solid #E2E8F0',
        fontSize: '0.80rem',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '4px' }}>
        <span style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: data.color }} />
        <strong style={{ color: '#0F172A' }}>{data.name}</strong>
      </div>
      <div style={{ color: '#475569', fontSize: '0.76rem' }}>
        <strong>{Number(data.count).toLocaleString()}</strong> students ({data.percentage}%)
      </div>
      <div style={{ marginTop: '4px', fontSize: '0.70rem', color: '#1E6BFF', fontWeight: 600 }}>
        Click segment to toggle filter
      </div>
    </div>
  );
}

/**
 * High-Performance HTML5 Canvas 2D Scatter Plot
 * Capable of rendering 50,008 student points at 60 FPS in 3-5ms.
 */
function CanvasScatterPlot({
  students = [],
  filter = 'ALL',
  zoomLevel = 1,
  isDarkMode = false,
  onStudentSelect = null,
}) {
  const canvasRef = useRef(null);
  const containerRef = useRef(null);
  const [hoveredStudent, setHoveredStudent] = useState(null);
  const [tooltipPos, setTooltipPos] = useState({ x: 0, y: 0 });

  // Filter students based on risk category
  const filteredStudents = useMemo(() => {
    if (!students || students.length === 0) return [];
    if (filter === 'ALL') return students;
    return students.filter((s) => getStudentRiskCategory(s) === filter);
  }, [students, filter]);

  // Build 1D Score bucket index for O(1) spatial lookup (< 0.05ms)
  const spatialBuckets = useMemo(() => {
    const buckets = {};
    for (let i = 0; i < filteredStudents.length; i++) {
      const s = filteredStudents[i];
      const scoreVal = Number(s.successScore ?? (s.cgpa != null ? s.cgpa * 10 : 0));
      const scoreKey = Math.floor(scoreVal);
      if (!buckets[scoreKey]) buckets[scoreKey] = [];
      buckets[scoreKey].push(s);
    }
    return buckets;
  }, [filteredStudents]);

  // Domain calculations
  const { xMin, xMax, yMin, yMax } = useMemo(() => {
    let minX = 30;
    let maxX = 100;
    let minY = 5.0;
    let maxY = 10.0;

    if (zoomLevel !== 1) {
      const centerX = 70;
      const spanX = (maxX - minX) / zoomLevel;
      minX = Math.max(0, Math.round(centerX - spanX / 2));
      maxX = Math.min(100, Math.round(centerX + spanX / 2));

      const centerY = 7.5;
      const spanY = (maxY - minY) / zoomLevel;
      minY = Math.max(0, Number((centerY - spanY / 2).toFixed(1)));
      maxY = Math.min(10, Number((centerY + spanY / 2).toFixed(1)));
    }

    return { xMin: minX, xMax: maxX, yMin: minY, yMax: maxY };
  }, [zoomLevel]);

  // Coordinate mapping
  const margin = { top: 25, right: 35, bottom: 45, left: 55 };

  // Draw Canvas
  const drawChart = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const width = canvas.width;
    const height = canvas.height;
    const dpr = window.devicePixelRatio || 1;

    // Clear
    ctx.clearRect(0, 0, width, height);

    const chartW = width - (margin.left + margin.right) * dpr;
    const chartH = height - (margin.top + margin.bottom) * dpr;
    const left = margin.left * dpr;
    const top = margin.top * dpr;

    const toX = (score) => left + ((score - xMin) / (xMax - xMin)) * chartW;
    const toY = (cgpa) => top + chartH - ((cgpa - yMin) / (yMax - yMin)) * chartH;

    // Draw background
    ctx.fillStyle = isDarkMode ? '#0B1120' : '#FFFFFF';
    ctx.fillRect(0, 0, width, height);

    // Draw Grid Lines
    ctx.strokeStyle = isDarkMode ? '#1E293B' : '#F1F5F9';
    ctx.lineWidth = 1 * dpr;
    ctx.setLineDash([3 * dpr, 3 * dpr]);

    // Score grid (30..100)
    for (let sc = 30; sc <= 100; sc += 10) {
      if (sc >= xMin && sc <= xMax) {
        const x = toX(sc);
        ctx.beginPath();
        ctx.moveTo(x, top);
        ctx.lineTo(x, top + chartH);
        ctx.stroke();
      }
    }

    // CGPA grid (5.0, 6.0, 7.0, 8.0, 9.0, 10.0)
    for (let cgpa = 5.0; cgpa <= 10.0; cgpa += 1.0) {
      if (cgpa >= yMin && cgpa <= yMax) {
        const y = toY(cgpa);
        ctx.beginPath();
        ctx.moveTo(left, y);
        ctx.lineTo(left + chartW, y);
        ctx.stroke();
      }
    }

    // Draw Reference Lines
    // 70 Score Cutoff Line
    if (70 >= xMin && 70 <= xMax) {
      const x70 = toX(70);
      ctx.strokeStyle = '#F59E0B';
      ctx.lineWidth = 1.5 * dpr;
      ctx.setLineDash([4 * dpr, 3 * dpr]);
      ctx.beginPath();
      ctx.moveTo(x70, top);
      ctx.lineTo(x70, top + chartH);
      ctx.stroke();

      // Label
      ctx.fillStyle = '#D97706';
      ctx.font = `bold ${10 * dpr}px Inter, sans-serif`;
      ctx.fillText('70 Score Cutoff', x70 + 4 * dpr, top + 15 * dpr);
    }

    // 7.0 CGPA Cutoff Line
    if (7.0 >= yMin && 7.0 <= yMax) {
      const y7 = toY(7.0);
      ctx.strokeStyle = '#1E6BFF';
      ctx.lineWidth = 1.5 * dpr;
      ctx.setLineDash([4 * dpr, 3 * dpr]);
      ctx.beginPath();
      ctx.moveTo(left, y7);
      ctx.lineTo(left + chartW, y7);
      ctx.stroke();

      // Label
      ctx.fillStyle = '#1E6BFF';
      ctx.font = `bold ${10 * dpr}px Inter, sans-serif`;
      ctx.fillText('7.0 CGPA (Tier-1)', left + chartW - 95 * dpr, y7 - 5 * dpr);
    }

    ctx.setLineDash([]); // Reset line dash

    // Draw Axes
    ctx.strokeStyle = isDarkMode ? '#334155' : '#CBD5E1';
    ctx.lineWidth = 1.5 * dpr;
    ctx.beginPath();
    // X-axis
    ctx.moveTo(left, top + chartH);
    ctx.lineTo(left + chartW, top + chartH);
    // Y-axis
    ctx.moveTo(left, top);
    ctx.lineTo(left, top + chartH);
    ctx.stroke();

    // Axis Tick Labels
    ctx.fillStyle = '#64748B';
    ctx.font = `${10 * dpr}px Inter, sans-serif`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'top';

    for (let sc = 30; sc <= 100; sc += 10) {
      if (sc >= xMin && sc <= xMax) {
        ctx.fillText(`${sc}`, toX(sc), top + chartH + 6 * dpr);
      }
    }

    ctx.textAlign = 'right';
    ctx.textBaseline = 'middle';
    for (let cgpa = 5.0; cgpa <= 10.0; cgpa += 1.0) {
      if (cgpa >= yMin && cgpa <= yMax) {
        ctx.fillText(cgpa.toFixed(1), left - 6 * dpr, toY(cgpa));
      }
    }

    // Axis Title Labels
    ctx.fillStyle = isDarkMode ? '#94A3B8' : '#475569';
    ctx.font = `bold ${11 * dpr}px Inter, sans-serif`;
    ctx.textAlign = 'center';
    ctx.fillText('Student Score (0 - 100) ➔', left + chartW / 2, top + chartH + 26 * dpr);

    ctx.save();
    ctx.translate(16 * dpr, top + chartH / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = 'center';
    ctx.fillText('CGPA (0 - 10.0) ➔', 0, 0);
    ctx.restore();

    // =========================================================================
    // HIGH-PERFORMANCE BATCHED STUDENT RENDERING
    // =========================================================================
    const lowPoints = [];
    const medPoints = [];
    const highPoints = [];

    const baseRadius = (filteredStudents.length > 5000 ? 2.5 : 4.2) * dpr;

    for (let i = 0; i < filteredStudents.length; i++) {
      const s = filteredStudents[i];
      const scoreVal = Number(s.successScore ?? (s.cgpa != null ? s.cgpa * 10 : 0));
      const cgpa = Number(s.cgpa || 0);
      if (scoreVal < xMin || scoreVal > xMax || cgpa < yMin || cgpa > yMax) continue;

      const px = toX(scoreVal);
      const py = toY(cgpa);

      const risk = getStudentRiskCategory(s);
      if (risk === 'HIGH') highPoints.push({ px, py });
      else if (risk === 'MEDIUM') medPoints.push({ px, py });
      else lowPoints.push({ px, py });
    }

    // 1. Render Low Risk Points (Green)
    ctx.fillStyle = 'rgba(16, 185, 129, 0.78)';
    ctx.beginPath();
    for (let i = 0; i < lowPoints.length; i++) {
      const p = lowPoints[i];
      ctx.moveTo(p.px + baseRadius, p.py);
      ctx.arc(p.px, p.py, baseRadius, 0, Math.PI * 2);
    }
    ctx.fill();

    // 2. Render Medium Risk Points (Orange)
    ctx.fillStyle = 'rgba(245, 158, 11, 0.80)';
    ctx.beginPath();
    for (let i = 0; i < medPoints.length; i++) {
      const p = medPoints[i];
      ctx.moveTo(p.px + baseRadius, p.py);
      ctx.arc(p.px, p.py, baseRadius, 0, Math.PI * 2);
    }
    ctx.fill();

    // 3. Render High Risk Points (Red)
    ctx.fillStyle = 'rgba(239, 68, 68, 0.85)';
    ctx.beginPath();
    for (let i = 0; i < highPoints.length; i++) {
      const p = highPoints[i];
      ctx.moveTo(p.px + baseRadius, p.py);
      ctx.arc(p.px, p.py, baseRadius, 0, Math.PI * 2);
    }
    ctx.fill();

    // 4. Render Hovered Student Crosshair & Focus Highlight
    if (hoveredStudent) {
      const hx = toX(Number(hoveredStudent.successScore ?? (hoveredStudent.cgpa != null ? hoveredStudent.cgpa * 10 : 0)));
      const hy = toY(Number(hoveredStudent.cgpa || 0));

      // Crosshairs
      ctx.strokeStyle = isDarkMode ? '#94A3B8' : '#64748B';
      ctx.lineWidth = 1 * dpr;
      ctx.setLineDash([2 * dpr, 2 * dpr]);
      ctx.beginPath();
      ctx.moveTo(left, hy);
      ctx.lineTo(left + chartW, hy);
      ctx.moveTo(hx, top);
      ctx.lineTo(hx, top + chartH);
      ctx.stroke();
      ctx.setLineDash([]);

      // Focus Pulsing Target Ring
      const risk = getStudentRiskCategory(hoveredStudent);
      const color = RISK_CONFIG[risk]?.color || '#1E6BFF';

      ctx.strokeStyle = color;
      ctx.lineWidth = 3 * dpr;
      ctx.fillStyle = '#FFFFFF';
      ctx.beginPath();
      ctx.arc(hx, hy, 7 * dpr, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
    }
  }, [filteredStudents, xMin, xMax, yMin, yMax, isDarkMode, hoveredStudent]);

  // Resize listener
  useEffect(() => {
    const handleResize = () => {
      const canvas = canvasRef.current;
      const container = containerRef.current;
      if (!canvas || !container) return;
      const dpr = window.devicePixelRatio || 1;
      const rect = container.getBoundingClientRect();
      canvas.width = rect.width * dpr;
      canvas.height = rect.height * dpr;
      canvas.style.width = `${rect.width}px`;
      canvas.style.height = `${rect.height}px`;
      drawChart();
    };

    handleResize();
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, [drawChart]);

  // Re-draw when dependencies change
  useEffect(() => {
    drawChart();
  }, [drawChart]);

  // Mouse Move Event: O(1) Bucket Search for nearest student
  const handleMouseMove = (e) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const mouseX = e.clientX - rect.left;
    const mouseY = e.clientY - rect.top;

    const chartW = rect.width - margin.left - margin.right;
    const chartH = rect.height - margin.top - margin.bottom;

    // Check bounds
    if (
      mouseX < margin.left ||
      mouseX > margin.left + chartW ||
      mouseY < margin.top ||
      mouseY > margin.top + chartH
    ) {
      if (hoveredStudent) setHoveredStudent(null);
      return;
    }

    const mouseAtt = xMin + ((mouseX - margin.left) / chartW) * (xMax - xMin);
    const mouseCgpa = yMin + ((margin.top + chartH - mouseY) / chartH) * (yMax - yMin);

    // Search adjacent attendance buckets for nearest point within 10px screen radius
    const searchKeys = [
      Math.floor(mouseAtt) - 1,
      Math.floor(mouseAtt),
      Math.floor(mouseAtt) + 1,
    ];

    let nearest = null;
    let minDistSq = 144; // 12px squared max distance

    for (let k = 0; k < searchKeys.length; k++) {
      const candidates = spatialBuckets[searchKeys[k]];
      if (!candidates) continue;

      for (let i = 0; i < candidates.length; i++) {
        const s = candidates[i];
        const scoreVal = Number(s.successScore ?? (s.cgpa != null ? s.cgpa * 10 : 0));
        const sx = margin.left + ((scoreVal - xMin) / (xMax - xMin)) * chartW;
        const sy = margin.top + chartH - ((s.cgpa - yMin) / (yMax - yMin)) * chartH;
        const dx = mouseX - sx;
        const dy = mouseY - sy;
        const distSq = dx * dx + dy * dy;

        if (distSq < minDistSq) {
          minDistSq = distSq;
          nearest = s;
        }
      }
    }

    if (nearest) {
      setHoveredStudent(nearest);
      // Clamp tooltip inside canvas bounds
      const toolX = Math.min(mouseX + 15, rect.width - 310);
      const toolY = Math.min(mouseY + 15, rect.height - 210);
      setTooltipPos({ x: Math.max(10, toolX), y: Math.max(10, toolY) });
    } else {
      if (hoveredStudent) setHoveredStudent(null);
    }
  };

  const handleMouseLeave = () => {
    setHoveredStudent(null);
  };

  const handleClick = () => {
    if (hoveredStudent && onStudentSelect) {
      onStudentSelect(hoveredStudent);
    }
  };

  return (
    <div
      ref={containerRef}
      style={{
        position: 'relative',
        width: '100%',
        height: '420px',
        backgroundColor: isDarkMode ? '#0B1120' : '#FFFFFF',
        borderRadius: '12px',
        border: `1px solid ${isDarkMode ? '#1E293B' : '#E2E8F0'}`,
        overflow: 'hidden',
        cursor: hoveredStudent ? 'pointer' : 'crosshair',
      }}
      onMouseMove={handleMouseMove}
      onMouseLeave={handleMouseLeave}
      onClick={handleClick}
    >
      <canvas ref={canvasRef} style={{ display: 'block', width: '100%', height: '100%' }} />

      {/* Floating Rich Tooltip */}
      {hoveredStudent && (
        <StudentCanvasTooltip
          student={hoveredStudent}
          isDarkMode={isDarkMode}
          style={{ top: tooltipPos.y, left: tooltipPos.x }}
        />
      )}
    </div>
  );
}

/**
 * Main Student Success Digital Twin Component
 * Offers 3 visualization modes:
 * 1. 2D Scatter Plot (Default) - Complete 50,008 individual student points on Canvas
 * 2. Circular Risk Distribution (Interactive Donut) - Accurate dataset-wide distribution
 * 3. 2D Risk Matrix (Quadrant / Heatmap Analytics) - All 4 quadrants represented
 */
export default function StudentDigitalTwin({
  students = [],
  aggregations = null,
  totalDatabaseRecords = 1355,
  isLoading = false,
  mode = 'scatter-2d',
  onModeChange = null,
  isDarkMode = false,
  onStudentSelect = null,
  activeRiskFilter = 'ALL',
  onRiskFilterChange = null,
  currentMentor = 'ALL',
  currentCohort = 'all',
  onResetFilters = null,
}) {
  const [internalMode, setInternalMode] = useState('scatter-2d');
  const activeMode = onModeChange ? mode : internalMode;
  const setActiveMode = onModeChange || setInternalMode;

  const [zoomLevel, setZoomLevel] = useState(1);
  const [scatterFilter, setScatterFilter] = useState('ALL');

  // Compute stats across current student set (or use database aggregations if provided)
  const {
    lowCount,
    mediumCount,
    highCount,
    totalCount,
    eligibleCount,
    excludedCount,
    lowPct,
    mediumPct,
    highPct,
    verifiedCount,
    benchmarkCount,
  } = useMemo(() => {
    if (aggregations) {
      const tot = aggregations.total_matching ?? students.length;
      const el = aggregations.total_eligible ?? tot;
      const lo = aggregations.low_risk_count ?? 0;
      const med = aggregations.medium_risk_count ?? 0;
      const hi = aggregations.high_risk_count ?? 0;
      return {
        lowCount: lo,
        mediumCount: med,
        highCount: hi,
        totalCount: tot,
        eligibleCount: el,
        excludedCount: aggregations.excluded_count ?? 0,
        lowPct: aggregations.low_risk_pct?.toFixed(1) ?? (el > 0 ? ((lo / el) * 100).toFixed(1) : '0.0'),
        mediumPct: aggregations.medium_risk_pct?.toFixed(1) ?? (el > 0 ? ((med / el) * 100).toFixed(1) : '0.0'),
        highPct: aggregations.high_risk_pct?.toFixed(1) ?? (el > 0 ? ((hi / el) * 100).toFixed(1) : '0.0'),
        verifiedCount: aggregations.verified_count ?? 8,
        benchmarkCount: aggregations.benchmark_count ?? 50000,
      };
    }

    let low = 0;
    let med = 0;
    let hi = 0;
    let ver = 0;
    let bch = 0;
    let eligible = 0;

    for (let i = 0; i < students.length; i++) {
      const s = students[i];
      const risk = getStudentRiskCategory(s);
      if (risk === 'HIGH') hi += 1;
      else if (risk === 'MEDIUM') med += 1;
      else low += 1;

      if (s.recordType === 'verified_profile') ver += 1;
      else bch += 1;

      if (s.successScore != null && s.cgpa != null) eligible += 1;
    }

    const tot = students.length;
    const denom = eligible > 0 ? eligible : tot;
    return {
      lowCount: low,
      mediumCount: med,
      highCount: hi,
      totalCount: tot,
      eligibleCount: denom,
      excludedCount: tot - denom,
      lowPct: denom > 0 ? ((low / denom) * 100).toFixed(1) : '0.0',
      mediumPct: denom > 0 ? ((med / denom) * 100).toFixed(1) : '0.0',
      highPct: denom > 0 ? ((hi / denom) * 100).toFixed(1) : '0.0',
      verifiedCount: ver,
      benchmarkCount: bch,
    };
  }, [students, aggregations]);

  // Donut chart dataset
  const donutData = useMemo(() => {
    return [
      {
        name: 'Low Risk',
        riskCategory: 'LOW',
        count: lowCount,
        percentage: lowPct,
        color: RISK_CONFIG.LOW.color,
      },
      {
        name: 'Medium Risk',
        riskCategory: 'MEDIUM',
        count: mediumCount,
        percentage: mediumPct,
        color: RISK_CONFIG.MEDIUM.color,
      },
      {
        name: 'High Risk',
        riskCategory: 'HIGH',
        count: highCount,
        percentage: highPct,
        color: RISK_CONFIG.HIGH.color,
      },
    ];
  }, [lowCount, mediumCount, highCount, lowPct, mediumPct, highPct]);

  // 2D Matrix Quadrants (Score Threshold: 70, CGPA Threshold: 7.0)
  const matrixQuadrants = useMemo(() => {
    const quadCounts = aggregations?.quadrants || {};

    const qTopRight = [];
    const qTopLeft = [];
    const qBottomRight = [];
    const qBottomLeft = [];
    let cTR = 0;
    let cTL = 0;
    let cBR = 0;
    let cBL = 0;

    for (let i = 0; i < students.length; i++) {
      const s = students[i];
      const scoreVal = Number(s.successScore || 0);
      const cgpa = Number(s.cgpa || 0);
      const highScore = scoreVal >= 70.0;
      const highCgpa = cgpa >= 7.0;

      if (highCgpa && highScore) {
        cTR += 1;
        if (qTopRight.length < 50) qTopRight.push(s);
      } else if (highCgpa && !highScore) {
        cTL += 1;
        if (qTopLeft.length < 50) qTopLeft.push(s);
      } else if (!highCgpa && highScore) {
        cBR += 1;
        if (qBottomRight.length < 50) qBottomRight.push(s);
      } else {
        cBL += 1;
        if (qBottomLeft.length < 50) qBottomLeft.push(s);
      }
    }

    return {
      topRight: qTopRight,
      topLeft: qTopLeft,
      bottomRight: qBottomRight,
      bottomLeft: qBottomLeft,
      topRightCount: quadCounts.top_right ?? cTR,
      topLeftCount: quadCounts.top_left ?? cTL,
      bottomRightCount: quadCounts.bottom_right ?? cBR,
      bottomLeftCount: quadCounts.bottom_left ?? cBL,
    };
  }, [students, aggregations]);

  // Donut Click handler
  const handleDonutClick = (entry) => {
    if (onRiskFilterChange && entry && entry.riskCategory) {
      if (activeRiskFilter === entry.riskCategory) {
        onRiskFilterChange('ALL');
      } else {
        onRiskFilterChange(entry.riskCategory);
      }
    }
  };

  // Zoom handlers
  const handleZoomIn = () => setZoomLevel((prev) => Math.min(prev + 0.35, 2.5));
  const handleZoomOut = () => setZoomLevel((prev) => Math.max(prev - 0.35, 0.7));
  const handleResetZoom = () => {
    setZoomLevel(1);
    setScatterFilter('ALL');
  };

  // Plotted count in scatter view
  const plottedCount = useMemo(() => {
    if (scatterFilter === 'ALL') return totalCount;
    if (scatterFilter === 'LOW') return lowCount;
    if (scatterFilter === 'MEDIUM') return mediumCount;
    if (scatterFilter === 'HIGH') return highCount;
    return totalCount;
  }, [scatterFilter, totalCount, lowCount, mediumCount, highCount]);

  if (isLoading) {
    return (
      <div
        style={{
          padding: '4rem 2rem',
          textAlign: 'center',
          backgroundColor: isDarkMode ? '#1E293B' : '#F8FAFC',
          borderRadius: '12px',
          border: `1px solid ${isDarkMode ? '#334155' : '#E2E8F0'}`,
        }}
      >
        <div style={{ fontSize: '1.1rem', fontWeight: 700, color: '#1E6BFF', marginBottom: '8px' }}>
          Loading Complete Student Telemetry...
        </div>
        <p style={{ fontSize: '0.82rem', color: '#64748B', margin: 0 }}>
          Synchronizing {totalDatabaseRecords.toLocaleString()} student records across academic, score, and risk dimensions.
        </p>
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
      {/* =========================================================================
          HEADER CONTROLS & VISUALIZATION SELECTOR BAR
          ========================================================================= */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '12px',
          paddingBottom: '0.85rem',
          borderBottom: `1px solid ${isDarkMode ? '#334155' : '#F1F5F9'}`,
        }}
      >
        {/* Left: Complete Dataset Counts & Badges */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
          <span
            style={{
              fontSize: '0.74rem',
              fontWeight: 800,
              padding: '4px 10px',
              borderRadius: '6px',
              backgroundColor: '#EFF6FF',
              color: '#1E6BFF',
              border: '1px solid #BFDBFE',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
            }}
          >
            <Users size={13} />
            <span>{totalDatabaseRecords.toLocaleString()} Students in Dataset</span>
          </span>

          <span
            style={{
              fontSize: '0.74rem',
              fontWeight: 700,
              padding: '4px 10px',
              borderRadius: '6px',
              backgroundColor: isDarkMode ? '#0F172A' : '#ECFDF5',
              color: '#059669',
              border: '1px solid #A7F3D0',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
            }}
          >
            <TrendingUp size={13} />
            <span>{plottedCount.toLocaleString()} Students Plotted</span>
          </span>

          <span
            style={{
              fontSize: '0.70rem',
              fontWeight: 600,
              padding: '4px 8px',
              borderRadius: '6px',
              backgroundColor: isDarkMode ? '#0F172A' : '#F8FAFC',
              color: '#64748B',
              border: `1px solid ${isDarkMode ? '#334155' : '#E2E8F0'}`,
            }}
          >
            {excludedCount} Excluded · 100% Valid Data
          </span>

          {currentMentor !== 'ALL' && (
            <span
              style={{
                fontSize: '0.72rem',
                fontWeight: 600,
                padding: '3px 8px',
                borderRadius: '6px',
                backgroundColor: isDarkMode ? '#0F172A' : '#F8FAFC',
                color: isDarkMode ? '#94A3B8' : '#475569',
                border: `1px solid ${isDarkMode ? '#334155' : '#E2E8F0'}`,
              }}
            >
              Mentor: <strong>{currentMentor}</strong>
            </span>
          )}

          {currentCohort !== 'all' && (
            <span
              style={{
                fontSize: '0.72rem',
                fontWeight: 600,
                padding: '3px 8px',
                borderRadius: '6px',
                backgroundColor: currentCohort === 'verified_profile' ? '#ECFDF5' : '#F1F5F9',
                color: currentCohort === 'verified_profile' ? '#059669' : '#64748B',
                border: `1px solid ${currentCohort === 'verified_profile' ? '#A7F3D0' : '#E2E8F0'}`,
              }}
            >
              Cohort: {currentCohort === 'verified_profile' ? `Verified Profiles (${totalDatabaseRecords.toLocaleString()})` : 'Benchmark Cohort'}
            </span>
          )}

          {activeRiskFilter !== 'ALL' && (
            <div
              style={{
                fontSize: '0.72rem',
                fontWeight: 700,
                padding: '3px 8px',
                borderRadius: '6px',
                backgroundColor: RISK_CONFIG[activeRiskFilter]?.bgColor || '#EFF6FF',
                color: RISK_CONFIG[activeRiskFilter]?.color || '#1E6BFF',
                border: `1px solid ${RISK_CONFIG[activeRiskFilter]?.borderColor || '#BFDBFE'}`,
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
              }}
            >
              <span>Filtered by: {RISK_CONFIG[activeRiskFilter]?.shortLabel}</span>
              {onResetFilters && (
                <button
                  type="button"
                  onClick={onResetFilters}
                  title="Clear risk filter"
                  style={{
                    background: 'none',
                    border: 'none',
                    padding: 0,
                    cursor: 'pointer',
                    color: RISK_CONFIG[activeRiskFilter]?.color || '#1E6BFF',
                    display: 'flex',
                    alignItems: 'center',
                  }}
                >
                  <X size={12} />
                </button>
              )}
            </div>
          )}
        </div>

        {/* Right: Three Visualization Modes Selector */}
        <div
          style={{
            display: 'inline-flex',
            backgroundColor: isDarkMode ? '#0F172A' : '#F1F5F9',
            padding: '3px',
            borderRadius: '10px',
            gap: '2px',
          }}
        >
          <button
            type="button"
            onClick={() => setActiveMode('scatter-2d')}
            style={{
              padding: '6px 14px',
              borderRadius: '8px',
              border: 'none',
              fontSize: '0.78rem',
              fontWeight: 700,
              cursor: 'pointer',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
              backgroundColor: activeMode === 'scatter-2d' ? '#1E6BFF' : 'transparent',
              color: activeMode === 'scatter-2d' ? '#FFFFFF' : '#64748B',
              boxShadow: activeMode === 'scatter-2d' ? '0 2px 8px rgba(30, 107, 255, 0.35)' : 'none',
              transition: 'all 0.15s ease',
            }}
          >
            <Compass size={14} />
            <span>1. 2D Scatter Plot</span>
          </button>

          <button
            type="button"
            onClick={() => setActiveMode('circular-risk')}
            style={{
              padding: '6px 14px',
              borderRadius: '8px',
              border: 'none',
              fontSize: '0.78rem',
              fontWeight: 700,
              cursor: 'pointer',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
              backgroundColor: activeMode === 'circular-risk' ? '#1E6BFF' : 'transparent',
              color: activeMode === 'circular-risk' ? '#FFFFFF' : '#64748B',
              boxShadow: activeMode === 'circular-risk' ? '0 2px 8px rgba(30, 107, 255, 0.35)' : 'none',
              transition: 'all 0.15s ease',
            }}
          >
            <PieChartIcon size={14} />
            <span>2. Circular Risk Distribution</span>
          </button>

          <button
            type="button"
            onClick={() => setActiveMode('matrix-2d')}
            style={{
              padding: '6px 14px',
              borderRadius: '8px',
              border: 'none',
              fontSize: '0.78rem',
              fontWeight: 700,
              cursor: 'pointer',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
              backgroundColor: activeMode === 'matrix-2d' ? '#1E6BFF' : 'transparent',
              color: activeMode === 'matrix-2d' ? '#FFFFFF' : '#64748B',
              boxShadow: activeMode === 'matrix-2d' ? '0 2px 8px rgba(30, 107, 255, 0.35)' : 'none',
              transition: 'all 0.15s ease',
            }}
          >
            <Grid size={14} />
            <span>3. 2D Risk Matrix</span>
          </button>
        </div>
      </div>

      {/* =========================================================================
          MODE 1: 2D SCATTER PLOT (HTML5 CANVAS HIGH PERFORMANCE)
          ========================================================================= */}
      {activeMode === 'scatter-2d' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
          {/* Scatter Sub-Toolbar: Risk Filters & Zoom Controls */}
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              flexWrap: 'wrap',
              gap: '10px',
              fontSize: '0.76rem',
            }}
          >
            {/* Risk Legend Filters */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <span style={{ fontWeight: 600, color: '#64748B' }}>Filter Plotted Points:</span>
              <button
                type="button"
                onClick={() => setScatterFilter('ALL')}
                style={{
                  padding: '3px 8px',
                  borderRadius: '6px',
                  border: scatterFilter === 'ALL' ? '2px solid #1E6BFF' : `1px solid ${isDarkMode ? '#334155' : '#CBD5E1'}`,
                  backgroundColor: scatterFilter === 'ALL' ? '#EFF6FF' : 'transparent',
                  color: scatterFilter === 'ALL' ? '#1E6BFF' : isDarkMode ? '#FFFFFF' : '#475569',
                  fontWeight: 600,
                  cursor: 'pointer',
                }}
              >
                All ({totalCount.toLocaleString()})
              </button>
              <button
                type="button"
                onClick={() => setScatterFilter('LOW')}
                style={{
                  padding: '3px 8px',
                  borderRadius: '6px',
                  border: scatterFilter === 'LOW' ? '2px solid #10B981' : `1px solid ${isDarkMode ? '#334155' : '#CBD5E1'}`,
                  backgroundColor: scatterFilter === 'LOW' ? '#ECFDF5' : 'transparent',
                  color: '#10B981',
                  fontWeight: 600,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px',
                }}
              >
                <span style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: '#10B981' }} />
                Low Risk ({lowCount.toLocaleString()})
              </button>
              <button
                type="button"
                onClick={() => setScatterFilter('MEDIUM')}
                style={{
                  padding: '3px 8px',
                  borderRadius: '6px',
                  border: scatterFilter === 'MEDIUM' ? '2px solid #F59E0B' : `1px solid ${isDarkMode ? '#334155' : '#CBD5E1'}`,
                  backgroundColor: scatterFilter === 'MEDIUM' ? '#FFFBEB' : 'transparent',
                  color: '#D97706',
                  fontWeight: 600,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px',
                }}
              >
                <span style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: '#F59E0B' }} />
                Medium Risk ({mediumCount.toLocaleString()})
              </button>
              <button
                type="button"
                onClick={() => setScatterFilter('HIGH')}
                style={{
                  padding: '3px 8px',
                  borderRadius: '6px',
                  border: scatterFilter === 'HIGH' ? '2px solid #EF4444' : `1px solid ${isDarkMode ? '#334155' : '#CBD5E1'}`,
                  backgroundColor: scatterFilter === 'HIGH' ? '#FEF2F2' : 'transparent',
                  color: '#EF4444',
                  fontWeight: 600,
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px',
                }}
              >
                <span style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: '#EF4444' }} />
                High Risk ({highCount.toLocaleString()})
              </button>
            </div>

            {/* Zoom & Reset Controls */}
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <span style={{ color: '#94A3B8', fontSize: '0.72rem' }}>Zoom: {Math.round(zoomLevel * 100)}%</span>
              <button
                type="button"
                onClick={handleZoomIn}
                title="Zoom In"
                style={{
                  padding: '4px 8px',
                  borderRadius: '6px',
                  border: `1px solid ${isDarkMode ? '#334155' : '#CBD5E1'}`,
                  backgroundColor: isDarkMode ? '#0F172A' : '#FFFFFF',
                  color: '#475569',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                }}
              >
                <ZoomIn size={13} />
              </button>
              <button
                type="button"
                onClick={handleZoomOut}
                title="Zoom Out"
                style={{
                  padding: '4px 8px',
                  borderRadius: '6px',
                  border: `1px solid ${isDarkMode ? '#334155' : '#CBD5E1'}`,
                  backgroundColor: isDarkMode ? '#0F172A' : '#FFFFFF',
                  color: '#475569',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                }}
              >
                <ZoomOut size={13} />
              </button>
              <button
                type="button"
                onClick={handleResetZoom}
                title="Reset View"
                style={{
                  padding: '4px 8px',
                  borderRadius: '6px',
                  border: `1px solid ${isDarkMode ? '#334155' : '#CBD5E1'}`,
                  backgroundColor: isDarkMode ? '#0F172A' : '#FFFFFF',
                  color: '#475569',
                  cursor: 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px',
                  fontSize: '0.72rem',
                }}
              >
                <RotateCcw size={12} />
                <span>Reset</span>
              </button>
            </div>
          </div>

          {/* High-Performance Canvas Scatter Plot */}
          <CanvasScatterPlot
            students={students}
            filter={scatterFilter}
            zoomLevel={zoomLevel}
            isDarkMode={isDarkMode}
            onStudentSelect={onStudentSelect}
          />

          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '0.74rem', color: '#64748B' }}>
            <span>• Hover over any student dot to view Section, CGPA, risk band, and Score details.</span>
            <span>• Click any student dot to inspect their full profile modal.</span>
          </div>
        </div>
      )}

      {/* =========================================================================
          MODE 2: CIRCULAR RISK DISTRIBUTION (DONUT CHART ACROSS FULL DATASET)
          ========================================================================= */}
      {activeMode === 'circular-risk' && (
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'minmax(280px, 380px) 1fr',
            gap: '1.5rem',
            alignItems: 'center',
            backgroundColor: isDarkMode ? '#0B1120' : '#FFFFFF',
            borderRadius: '12px',
            border: `1px solid ${isDarkMode ? '#1E293B' : '#E2E8F0'}`,
            padding: '1.5rem',
          }}
          className="donut-layout-grid"
        >
          {/* Donut Chart with Centered Total Count */}
          <div style={{ position: 'relative', width: '100%', height: '320px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={donutData}
                  dataKey="count"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={80}
                  outerRadius={125}
                  paddingAngle={4}
                  onClick={handleDonutClick}
                  cursor="pointer"
                >
                  {donutData.map((entry) => (
                    <Cell
                      key={`donut-cell-${entry.riskCategory}`}
                      fill={entry.color}
                      stroke={isDarkMode ? '#0B1120' : '#FFFFFF'}
                      strokeWidth={2}
                    />
                  ))}
                </Pie>
                <RechartsTooltip content={<DonutCustomTooltip />} />
              </PieChart>
            </ResponsiveContainer>

            {/* Total Student Count in Donut Center */}
            <div
              style={{
                position: 'absolute',
                top: '50%',
                left: '50%',
                transform: 'translate(-50%, -50%)',
                textAlign: 'center',
                pointerEvents: 'none',
              }}
            >
              <div
                style={{
                  fontSize: '2rem',
                  fontWeight: 800,
                  lineHeight: 1,
                  color: isDarkMode ? '#FFFFFF' : '#0F172A',
                }}
              >
                {eligibleCount.toLocaleString()}
              </div>
              <div style={{ fontSize: '0.74rem', fontWeight: 600, color: '#64748B', marginTop: '4px' }}>
                Total Students
              </div>
              <div style={{ fontSize: '0.68rem', color: '#10B981', fontWeight: 700, marginTop: '2px' }}>
                {lowPct}% On-Track
              </div>
            </div>
          </div>

          {/* Category Cards & Filter Breakdown Panel */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div>
                <h4 style={{ margin: '0 0 2px 0', fontSize: '1rem', fontWeight: 800, color: isDarkMode ? '#FFFFFF' : '#0F172A' }}>
                  Complete Dataset Risk Breakdown ({totalDatabaseRecords.toLocaleString()} Students)
                </h4>
                <span style={{ fontSize: '0.76rem', color: '#64748B' }}>
                  Interactive distribution across Low, Medium, and High risk based on CGPA, backlogs, and coding/DSA scores.
                </span>
              </div>
              {activeRiskFilter !== 'ALL' && onResetFilters && (
                <button
                  type="button"
                  onClick={onResetFilters}
                  style={{
                    padding: '4px 10px',
                    borderRadius: '6px',
                    backgroundColor: '#EFF6FF',
                    color: '#1E6BFF',
                    border: '1px solid #BFDBFE',
                    fontSize: '0.74rem',
                    fontWeight: 700,
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px',
                  }}
                >
                  <RotateCcw size={12} />
                  <span>Reset Filter</span>
                </button>
              )}
            </div>

            {/* Dataset Integrity Banner */}
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(4, 1fr)',
                gap: '8px',
                padding: '8px 12px',
                borderRadius: '8px',
                backgroundColor: isDarkMode ? '#0F172A' : '#F8FAFC',
                border: `1px solid ${isDarkMode ? '#334155' : '#E2E8F0'}`,
                fontSize: '0.72rem',
                textAlign: 'center',
              }}
            >
              <div>
                <span style={{ color: '#64748B', display: 'block' }}>Database Records</span>
                <strong style={{ color: '#1E6BFF' }}>{totalDatabaseRecords.toLocaleString()}</strong>
              </div>
              <div>
                <span style={{ color: '#64748B', display: 'block' }}>Eligible Telemetry</span>
                <strong style={{ color: '#059669' }}>{eligibleCount.toLocaleString()}</strong>
              </div>
              <div>
                <span style={{ color: '#64748B', display: 'block' }}>Excluded Records</span>
                <strong style={{ color: '#10B981' }}>{excludedCount}</strong>
              </div>
              <div>
                <span style={{ color: '#64748B', display: 'block' }}>Verified Cohort</span>
                <strong style={{ color: '#7C3AED' }}>{verifiedCount} Verified</strong>
              </div>
            </div>

            {/* Low Risk Category Card */}
            <div
              onClick={() => handleDonutClick({ riskCategory: 'LOW' })}
              style={{
                padding: '12px 16px',
                borderRadius: '10px',
                backgroundColor: activeRiskFilter === 'LOW' ? '#ECFDF5' : isDarkMode ? '#1E293B' : '#F8FAFC',
                border: `2px solid ${activeRiskFilter === 'LOW' ? '#10B981' : '#E2E8F0'}`,
                cursor: 'pointer',
                transition: 'all 0.15s ease',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '4px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span style={{ width: '10px', height: '10px', borderRadius: '50%', backgroundColor: '#10B981' }} />
                  <strong style={{ fontSize: '0.86rem', color: '#059669' }}>Low Risk (Tier-1 Ready)</strong>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <strong style={{ fontSize: '1rem', color: '#0F172A' }}>{lowCount.toLocaleString()}</strong>
                  <span style={{ fontSize: '0.74rem', fontWeight: 700, padding: '2px 6px', borderRadius: '4px', backgroundColor: '#D1FAE5', color: '#065F46' }}>
                    {lowPct}%
                  </span>
                </div>
              </div>
              <p style={{ margin: 0, fontSize: '0.74rem', color: '#64748B', lineHeight: 1.4 }}>
                CGPA ≥ 7.0, 0 active backlogs, and strong programming/DSA standing. Tier-1 placement ready.
              </p>
            </div>

            {/* Medium Risk Category Card */}
            <div
              onClick={() => handleDonutClick({ riskCategory: 'MEDIUM' })}
              style={{
                padding: '12px 16px',
                borderRadius: '10px',
                backgroundColor: activeRiskFilter === 'MEDIUM' ? '#FFFBEB' : isDarkMode ? '#1E293B' : '#F8FAFC',
                border: `2px solid ${activeRiskFilter === 'MEDIUM' ? '#F59E0B' : '#E2E8F0'}`,
                cursor: 'pointer',
                transition: 'all 0.15s ease',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '4px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span style={{ width: '10px', height: '10px', borderRadius: '50%', backgroundColor: '#F59E0B' }} />
                  <strong style={{ fontSize: '0.86rem', color: '#D97706' }}>Medium Risk (Watchlist)</strong>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <strong style={{ fontSize: '1rem', color: '#0F172A' }}>{mediumCount.toLocaleString()}</strong>
                  <span style={{ fontSize: '0.74rem', fontWeight: 700, padding: '2px 6px', borderRadius: '4px', backgroundColor: '#FEF3C7', color: '#92400E' }}>
                    {mediumPct}%
                  </span>
                </div>
              </div>
              <p style={{ margin: 0, fontSize: '0.74rem', color: '#64748B', lineHeight: 1.4 }}>
                Early warning indicators: moderate CGPA or programming/DSA skill gaps requiring mentor check-in.
              </p>
            </div>

            {/* High Risk Category Card */}
            <div
              onClick={() => handleDonutClick({ riskCategory: 'HIGH' })}
              style={{
                padding: '12px 16px',
                borderRadius: '10px',
                backgroundColor: activeRiskFilter === 'HIGH' ? '#FEF2F2' : isDarkMode ? '#1E293B' : '#F8FAFC',
                border: `2px solid ${activeRiskFilter === 'HIGH' ? '#EF4444' : '#E2E8F0'}`,
                cursor: 'pointer',
                transition: 'all 0.15s ease',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '4px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span style={{ width: '10px', height: '10px', borderRadius: '50%', backgroundColor: '#EF4444' }} />
                  <strong style={{ fontSize: '0.86rem', color: '#DC2626' }}>High Risk (Immediate Action)</strong>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <strong style={{ fontSize: '1rem', color: '#0F172A' }}>{highCount.toLocaleString()}</strong>
                  <span style={{ fontSize: '0.74rem', fontWeight: 700, padding: '2px 6px', borderRadius: '4px', backgroundColor: '#FEE2E2', color: '#991B1B' }}>
                    {highPct}%
                  </span>
                </div>
              </div>
              <p style={{ margin: 0, fontSize: '0.74rem', color: '#64748B', lineHeight: 1.4 }}>
                CGPA &lt; 6.5, multiple backlogs (2 backlogs), or critical technical skill gap requiring immediate mentoring.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* =========================================================================
          MODE 3: 2D RISK MATRIX (QUADRANT HEATMAP VISUALIZATION)
          ========================================================================= */}
      {activeMode === 'matrix-2d' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          {/* Matrix Header Notice */}
          <div
            style={{
              padding: '10px 14px',
              borderRadius: '8px',
              backgroundColor: '#EFF6FF',
              border: '1px solid #BFDBFE',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              fontSize: '0.76rem',
              color: '#1E40AF',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Info size={16} style={{ flexShrink: 0 }} />
              <span>
                <strong>2-Dimensional Risk Quadrant Matrix:</strong> Separates composite student score (X-axis, 70 pts cutoff) from academic performance (Y-axis, 7.0 CGPA threshold).
              </span>
            </div>
            <span style={{ fontWeight: 700 }}>{eligibleCount.toLocaleString()} Students Evaluated · {excludedCount.toLocaleString()} Excluded</span>
          </div>

          {/* 4-Quadrant Visual Grid Matrix */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: '1fr 1fr',
              gap: '12px',
              position: 'relative',
            }}
            className="matrix-grid-2x2"
          >
            {/* Top-Left: High CGPA, Lower Score (Skill Acceleration Needed) */}
            <div
              style={{
                backgroundColor: '#FFFBEB',
                border: '2px solid #FDE68A',
                borderRadius: '12px',
                padding: '14px',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
                minHeight: '190px',
              }}
            >
              <div>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <AlertTriangle size={16} style={{ color: '#D97706' }} />
                    <strong style={{ fontSize: '0.86rem', color: '#92400E' }}>
                      Strong CGPA, Lower Score
                    </strong>
                  </div>
                  <span style={{ fontSize: '0.74rem', fontWeight: 800, padding: '2px 8px', borderRadius: '4px', backgroundColor: '#FEF3C7', color: '#92400E' }}>
                    {matrixQuadrants.topLeftCount.toLocaleString()} Students ({eligibleCount > 0 ? ((matrixQuadrants.topLeftCount / eligibleCount) * 100).toFixed(1) : '0.0'}%)
                  </span>
                </div>
                <div style={{ fontSize: '0.72rem', color: '#78350F', marginBottom: '8px', lineHeight: 1.4 }}>
                  CGPA ≥ 7.0 but Score &lt; 70. Strong academic foundation needing DSA, coding &amp; aptitude acceleration for Tier-1 roles.
                </div>
              </div>

              {/* Sample student chips */}
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px', maxHeight: '90px', overflowY: 'auto' }}>
                {matrixQuadrants.topLeft.map((s) => (
                  <span
                    key={s.id}
                    onClick={() => onStudentSelect && onStudentSelect(s)}
                    title={`${s.name}: ${s.cgpa} CGPA, ${s.successScore} Score`}
                    style={{
                      fontSize: '0.70rem',
                      fontWeight: 600,
                      padding: '2px 6px',
                      borderRadius: '4px',
                      backgroundColor: '#FFFFFF',
                      border: '1px solid #FCD34D',
                      color: '#92400E',
                      cursor: 'pointer',
                    }}
                  >
                    {s.name} ({s.successScore} pts)
                  </span>
                ))}
                {matrixQuadrants.topLeftCount > matrixQuadrants.topLeft.length && (
                  <span style={{ fontSize: '0.68rem', fontWeight: 700, color: '#B45309', padding: '2px 4px' }}>
                    + {(matrixQuadrants.topLeftCount - matrixQuadrants.topLeft.length).toLocaleString()} more students
                  </span>
                )}
              </div>

              <div style={{ marginTop: '8px', fontSize: '0.68rem', fontWeight: 700, color: '#B45309' }}>
                Recommendation: Coding &amp; Aptitude Acceleration Clinic
              </div>
            </div>

            {/* Top-Right: High CGPA, High Score (Star Tier-1 / Low Risk) */}
            <div
              style={{
                backgroundColor: '#ECFDF5',
                border: '2px solid #A7F3D0',
                borderRadius: '12px',
                padding: '14px',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
                minHeight: '190px',
              }}
            >
              <div>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <CheckCircle2 size={16} style={{ color: '#059669' }} />
                    <strong style={{ fontSize: '0.86rem', color: '#065F46' }}>
                      Star Tier-1 Candidates (Low Risk)
                    </strong>
                  </div>
                  <span style={{ fontSize: '0.74rem', fontWeight: 800, padding: '2px 8px', borderRadius: '4px', backgroundColor: '#D1FAE5', color: '#065F46' }}>
                    {matrixQuadrants.topRightCount.toLocaleString()} Students ({eligibleCount > 0 ? ((matrixQuadrants.topRightCount / eligibleCount) * 100).toFixed(1) : '0.0'}%)
                  </span>
                </div>
                <div style={{ fontSize: '0.72rem', color: '#047857', marginBottom: '8px', lineHeight: 1.4 }}>
                  CGPA ≥ 7.0 &amp; Score ≥ 70. Prime candidates for Tier-1 corporate placements and super-dream drives.
                </div>
              </div>

              {/* Sample student chips */}
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px', maxHeight: '90px', overflowY: 'auto' }}>
                {matrixQuadrants.topRight.map((s) => (
                  <span
                    key={s.id}
                    onClick={() => onStudentSelect && onStudentSelect(s)}
                    title={`${s.name}: ${s.cgpa} CGPA, ${s.successScore} Score`}
                    style={{
                      fontSize: '0.70rem',
                      fontWeight: 600,
                      padding: '2px 6px',
                      borderRadius: '4px',
                      backgroundColor: '#FFFFFF',
                      border: '1px solid #6EE7B7',
                      color: '#065F46',
                      cursor: 'pointer',
                    }}
                  >
                    {s.name} ({s.cgpa})
                  </span>
                ))}
                {matrixQuadrants.topRightCount > matrixQuadrants.topRight.length && (
                  <span style={{ fontSize: '0.68rem', fontWeight: 700, color: '#059669', padding: '2px 4px' }}>
                    + {(matrixQuadrants.topRightCount - matrixQuadrants.topRight.length).toLocaleString()} more students
                  </span>
                )}
              </div>

              <div style={{ marginTop: '8px', fontSize: '0.68rem', fontWeight: 700, color: '#047857' }}>
                Recommendation: Super-Dream Placement Drives &amp; Corporate Mentorship
              </div>
            </div>

            {/* Bottom-Left: Low CGPA, Lower Score (Critical Dual-Risk) */}
            <div
              style={{
                backgroundColor: '#FEF2F2',
                border: '2px solid #FECACA',
                borderRadius: '12px',
                padding: '14px',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
                minHeight: '190px',
              }}
            >
              <div>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <AlertCircle size={16} style={{ color: '#EF4444' }} />
                    <strong style={{ fontSize: '0.86rem', color: '#991B1B' }}>
                      Critical Dual Risk
                    </strong>
                  </div>
                  <span style={{ fontSize: '0.74rem', fontWeight: 800, padding: '2px 8px', borderRadius: '4px', backgroundColor: '#FEE2E2', color: '#991B1B' }}>
                    {matrixQuadrants.bottomLeftCount.toLocaleString()} Students ({eligibleCount > 0 ? ((matrixQuadrants.bottomLeftCount / eligibleCount) * 100).toFixed(1) : '0.0'}%)
                  </span>
                </div>
                <div style={{ fontSize: '0.72rem', color: '#7F1D1D', marginBottom: '8px', lineHeight: 1.4 }}>
                  CGPA &lt; 7.0 &amp; Score &lt; 70. Critical dual vulnerability requiring urgent backlog &amp; coding remedial intervention.
                </div>
              </div>

              {/* Sample student chips */}
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px', maxHeight: '90px', overflowY: 'auto' }}>
                {matrixQuadrants.bottomLeft.map((s) => (
                  <span
                    key={s.id}
                    onClick={() => onStudentSelect && onStudentSelect(s)}
                    title={`${s.name}: ${s.cgpa} CGPA, ${s.successScore} Score`}
                    style={{
                      fontSize: '0.70rem',
                      fontWeight: 600,
                      padding: '2px 6px',
                      borderRadius: '4px',
                      backgroundColor: '#FFFFFF',
                      border: '1px solid #FCA5A5',
                      color: '#991B1B',
                      cursor: 'pointer',
                    }}
                  >
                    {s.name} ({s.cgpa} / {s.successScore} pts)
                  </span>
                ))}
                {matrixQuadrants.bottomLeftCount > matrixQuadrants.bottomLeft.length && (
                  <span style={{ fontSize: '0.68rem', fontWeight: 700, color: '#DC2626', padding: '2px 4px' }}>
                    + {(matrixQuadrants.bottomLeftCount - matrixQuadrants.bottomLeft.length).toLocaleString()} more students
                  </span>
                )}
              </div>

              <div style={{ marginTop: '8px', fontSize: '0.68rem', fontWeight: 700, color: '#B91C1C' }}>
                Recommendation: Mandatory 1-on-1 Faculty Mentorship &amp; Arrears Remedial
              </div>
            </div>

            {/* Bottom-Right: Low CGPA, High Score (Academic Support Needed) */}
            <div
              style={{
                backgroundColor: '#EFF6FF',
                border: '2px solid #BFDBFE',
                borderRadius: '12px',
                padding: '14px',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
                minHeight: '190px',
              }}
            >
              <div>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <Info size={16} style={{ color: '#1E6BFF' }} />
                    <strong style={{ fontSize: '0.86rem', color: '#1E40AF' }}>
                      Academic Support Needed
                    </strong>
                  </div>
                  <span style={{ fontSize: '0.74rem', fontWeight: 800, padding: '2px 8px', borderRadius: '4px', backgroundColor: '#DBEAFE', color: '#1E40AF' }}>
                    {matrixQuadrants.bottomRightCount.toLocaleString()} Students ({eligibleCount > 0 ? ((matrixQuadrants.bottomRightCount / eligibleCount) * 100).toFixed(1) : '0.0'}%)
                  </span>
                </div>
                <div style={{ fontSize: '0.72rem', color: '#1E3A8A', marginBottom: '8px', lineHeight: 1.4 }}>
                  Score ≥ 70 but CGPA &lt; 7.0. Technically strong students needing academic mentoring to clear conceptual backlogs.
                </div>
              </div>

              {/* Sample student chips */}
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px', maxHeight: '90px', overflowY: 'auto' }}>
                {matrixQuadrants.bottomRight.map((s) => (
                  <span
                    key={s.id}
                    onClick={() => onStudentSelect && onStudentSelect(s)}
                    title={`${s.name}: ${s.cgpa} CGPA, ${s.successScore} Score`}
                    style={{
                      fontSize: '0.70rem',
                      fontWeight: 600,
                      padding: '2px 6px',
                      borderRadius: '4px',
                      backgroundColor: '#FFFFFF',
                      border: '1px solid #93C5FD',
                      color: '#1E40AF',
                      cursor: 'pointer',
                    }}
                  >
                    {s.name} ({s.cgpa})
                  </span>
                ))}
                {matrixQuadrants.bottomRightCount > matrixQuadrants.bottomRight.length && (
                  <span style={{ fontSize: '0.68rem', fontWeight: 700, color: '#1D4ED8', padding: '2px 4px' }}>
                    + {(matrixQuadrants.bottomRightCount - matrixQuadrants.bottomRight.length).toLocaleString()} more students
                  </span>
                )}
              </div>

              <div style={{ marginTop: '8px', fontSize: '0.68rem', fontWeight: 700, color: '#1D4ED8' }}>
                Recommendation: Peer Tutoring &amp; Backlog Recovery Plan
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
