# Risk Analysis Layout Update

## Changes Made

### Chart Size
- **Reduced chart height**: Changed from 200px to 140px to match mockup proportions
- **Chart container**: Using `matrix-chart-small` class

### Middle Row Layout
- **Before**: 3-column layout (Chart + Top Drivers + SHAP Analysis)
- **After**: 2-column layout (Chart + Outcome Forecast card)
- **Grid**: `risk-chart-layout-simple` with `grid-template-columns: 1.2fr 1fr`
- **Chart**: Left side with smaller dimensions
- **Card**: Outcome Forecast card on the right side

### Bottom Row Layout
- **Before**: 3-column grid (Escalation Queue + Outcome Forecast + Interventions)
- **After**: 2-column grid (Escalation Queue + Interventions)
- **Grid**: `risk-bottom-grid-2col` with `grid-template-columns: repeat(2, 1fr)`
- **Removed**: Duplicate Outcome Forecast card from bottom row

### JSX Changes
- Updated `RiskAnalysis.jsx` lines 76-205
- Removed Top Drivers and SHAP Analysis panels
- Moved Outcome Forecast card from bottom to middle row
- Updated grid container class names

### CSS Changes
- Updated `App.css` with new grid layouts:
  - `.risk-chart-layout-simple`: 2-column grid for chart + card
  - `.risk-bottom-grid-2col`: 2-column grid for bottom cards
  - `.matrix-chart-small`: height 140px (reduced from 200px)

### Mockup Matching
Based on analysis of `risk_analysis.png`:
- Chart area approximately 140-150px tall (mockup showed ~151px at 1x)
- Proportion: Chart takes ~55% width, card takes ~45% width
- Layout matches the mockup structure: chart on left, one card on right

## Build Status
✅ Build successful - no errors
✅ All imports and exports intact
✅ Component structure valid

## Files Modified
- `frontend/src/pages/RiskAnalysis.jsx` - Layout structure
- `frontend/src/App.css` - Grid and chart sizing
