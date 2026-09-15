const JAF_CARD_SCHEMA = [
  { name: "entity", required: true, selector: { entity: { domain: "sensor" } } },
  { name: "temp_low_limit", required: true, selector: { entity: { domain: "sensor" } } },
  { name: "temp_high_limit", required: true, selector: { entity: { domain: "sensor" } } },
  { name: "output_low_limit", required: true, selector: { entity: { domain: "sensor" } } },
  { name: "output_gear", required: true, selector: { entity: { domain: "sensor" } } },
  { name: "output_calibration", required: true, selector: { entity: { domain: "sensor" } } },
  { name: "temp_control_logic", required: true, selector: { entity: { domain: "sensor" } } },
  { name: "work_mode", required: true, selector: { entity: { domain: "sensor" } } },
  {
    name: "device_version",
    selector: {
      select: { options: ["1.0", "2.0"], mode: "dropdown" }
    }
  },
];

const JAF_CARD_FIELD_LABELS = {
  entity: "Current Temperature",
  temp_low_limit: "Temperature Low Limit",
  temp_high_limit: "Temperature High Limit",
  output_low_limit: "Output Low Limit",
  output_gear: "Output Gear",
  output_calibration: "Output Calibration",
  temp_control_logic: "Temperature Control Logic",
  work_mode: "Work Mode",
  device_version: "Device Version (optional, default 1.0)",
};

class JAFVoltageRegulatorCard extends HTMLElement {
    constructor() {
      super();
      this._config = null;
      this._elements = {};
      this._lastGearVal = null;
      this._lastTemp = null;
      this._fanMaxRotation = 2600;
      this._fanMaxAirFlow = 80;
      this._rendered = false;
      this._hass = null;
      this._resetOverlayForcedUntil = 0;
      this._resetForceTimer = null;
    }

    disconnectedCallback() {
      if (this._resetForceTimer) {
        clearTimeout(this._resetForceTimer);
        this._resetForceTimer = null;
      }
    }

    setConfig(config) {
      const requiredProps = ['entity', 'output_low_limit', 
                            'temp_low_limit', 'temp_high_limit', 
                            'output_gear','temp_control_logic', 'output_calibration','work_mode'];
      
      if (!requiredProps.every(prop => config[prop])) {
        this.innerHTML = `<ha-card><div class="error">⚠️ Configurație incompletă!</div></ha-card>`;
        return;
      }
  
      this._config = config;
      
      if (!this._rendered) {
        this._renderCard();
        this._rendered = true;
      }
    }
  
    _renderCard() {
      this.innerHTML = `
        <style>
          ha-card {
            padding: 16px;
            font-family: sans-serif;
            background: #1a1a1a;
            color: #ccc;
            width: 100%;
          }
          .gauge-wrapper {
            display: flex;
            justify-content: center;
            align-items: center;
            margin: auto;
            position: relative;
            width: calc(200rem / 16);
            height: calc(100rem / 16);
          }
          .sensor-values-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            margin-top: 2rem;
            color: #ccc;
            gap: 10px;
          }
          .sensor-box {
            display: grid;
            grid-template-columns: auto 1fr;
            text-align: left;
            align-items: start;
            outline: 1px rgba(140, 140, 140, 0.4) solid;
            outline-offset: 2px;
            border-radius: 3px;
            padding: 5px 10px;
            margin: 5px;
            background: rgba(30, 30, 30, 0.7);
          }
          .sensor-box label {
            font-size: 0.7em;
            display: block;
            color: #ccc;
          }
          .s-values {
            font-size: 1em;
            font-weight: bold;
            color: #4fc3f7;
          }
          #outGear {
            font-size: 0.7em !important;
            text-align: center;
          }
          .icon-wrapper {
            width: 34px;
            height: 34px;
            border-radius: 50%;
            background: rgba(33,150,243, 0.2);
            display: flex;
            align-items: center;
            justify-content: center;
            margin-right: 10px;
          }
          .icon-wrapper ha-icon {
            color: rgb(33,150,243);
          }
          .animated-fan {
            position: absolute;
            top: 20px;
            left: 10px;
            width: 80px;
            height: 48px;
            display: grid;
            grid-column-templates: 1fr 1fr;
            align-items: center;
            justify-content: center;
          }
          #animated-fan-icon {
            --mdc-icon-size: 48px;
            width: 48px;
            height: 48px;
            color: #ccc;
          }
          .jafpng {
            position: absolute;
            top: 20px;
            right: 10px;
            align-content: right;
          }
          .jafpng img {
            width: 100px;
            height: auto;
          }
          .mask {
            position: relative;
            overflow: hidden;
            display: block;
            width: calc(200rem / 16);
            height: calc(100rem / 16);
          }
          .semi-circle {
            position: relative;
            display: block;
            width: inherit;
            height: inherit;
            margin: 3px -6px 0px 0px;
            background: conic-gradient(
              from -90deg at 50% 100%,
              hsl(190, 100%, 80%) 0deg,
              hsl(50, 100%, 50%) 70deg,
              hsl(20, 100%, 50%) 110deg,
              hsl(0, 100%, 40%) 200deg
            );
            border-top-left-radius: 100% 200%;
            border-top-right-radius: 100% 200%;
            overflow: hidden;
          }
          .semi-circle::before {
            content: "";
            position: absolute;
            bottom: 0;
            left: 50%;
            z-index: 2;
            width: 70%;
            height: 70%;
            transform: translateX(-50%);
            background: #1a1a1a;
            border-top-left-radius: 100% 200%;
            border-top-right-radius: 100% 200%;
          }
          .semi-circle--mask {
            position: absolute;
            display: block;
            top: 0;
            width: 100%;
            height: 100%;
            background: transparent;
            z-index: 3;
            transform: rotate(0deg);
            transform-origin: bottom center;
            transition: all 0.8s ease-in-out;
            backface-visibility: hidden;
            border-top-left-radius: 100% 200%;
            border-top-right-radius: 100% 200%;
          }
          .needle {
            position: absolute;
            top: calc(100% - 5px); 
            left: 10px; 
            width: 0; 
            height: 0; 
            border-top: 5px solid transparent; 
            border-bottom: 5px solid transparent; 
            border-right: 50px solid #d500f9;
            transform-origin: right center; 
            transform: rotate(0deg); 
            z-index: 5;
          }
          .needle-bottom-circle {
            position: absolute;
            left: 55px;
            top: calc(100% - 6px);
            width: 11px;
            height: 11px;
            border-radius: 80% 20%;
            transform: rotate(-45deg);
            background: #1a1a1a;
            z-index: 10;
          }
          .value-text {
            position: absolute;
            top: 50%;
            left: 50%;
            z-index: 3;
            transform: translate(-50%, 100%);
            font-size: 1.2rem;
            text-align: center;
            color: #e0e0e0;
            font-weight: bold;
          }
          .graduations {
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            pointer-events: none;
            transform: rotate(-90deg);
            z-index: 4;
          }
          .graduations .tick {
            position: absolute;
            bottom: 0;
            left: 50%;
            width: 2px;
            height: 10px;
            background: #fff;
            transform-origin: bottom center;
          }
          .graduations .tick.major {
            height: 14px;
            background: #f00;
          }
          .graduations .tick.medium {
            height: 12px;
            background: #ff0;
          }

          .power-button {
            position: absolute;
            top: 2px;
            left: 2px;
            width: 25px;
            height: 25px;
            border-radius: 50%;
            background-color: rgba(76, 175, 80, 0.2); /* verde deschis */
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            transition: background-color 0.3s;
          }

          .power-button ha-icon {
            color: #4caf50; /* verde */
          }

          .power-button:hover {
            background-color: rgba(76, 175, 80, 0.4);
          }

          .power-button.disabled {
            cursor: default;
            display: none;
          }

          .power-button.on ha-icon {
            color: rgb(76, 175, 80);
          }

          .power-button.off ha-icon {
            color: rgb(244, 67, 54);
          }

          .restart-button {
            position: absolute;
            top: 2px;
            right: 2px;
            width: 25px;
            height: 25px;
            border-radius: 50%;
            background-color: rgba(255, 230, 0, 0.2);
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            transition: background-color 0.3s;
          }
          .reset-overlay {
            position: absolute;
            top: 0; left: 0; right: 0; bottom: 0;
            background: rgba(0, 0, 0, 0.6);
            z-index: 999;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 10px;
          }

          .reset-text {
            color: #fff;
            font-size: 1.5rem;
            text-align: center;
            animation: pulse 2s infinite;
          }

          .confirm-overlay {
            position: absolute;
            top: 0; left: 0; right: 0; bottom: 0;
            background: rgba(0, 0, 0, 0.75);
            z-index: 1000;
            display: none;
            align-items: center;
            justify-content: center;
            border-radius: 10px;
          }
          .confirm-box {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 14px;
            padding: 0 16px;
            text-align: center;
          }
          .confirm-text {
            color: #fff;
            font-size: 1.1rem;
          }
          .confirm-actions {
            display: flex;
            gap: 12px;
          }
          .confirm-actions button {
            border: none;
            border-radius: 6px;
            padding: 8px 20px;
            font-size: 0.95rem;
            font-weight: bold;
            cursor: pointer;
          }
          .confirm-ok {
            background: rgba(76, 175, 80, 0.9);
            color: #fff;
          }
          .confirm-ok:hover {
            background: rgb(76, 175, 80);
          }
          .confirm-cancel {
            background: rgba(120, 120, 120, 0.5);
            color: #fff;
          }
          .confirm-cancel:hover {
            background: rgba(120, 120, 120, 0.8);
          }
          .value-text-min,
          .value-text-max {
            position: absolute;
            font-size: 0.6rem;
            top: 100%;
          }
          .value-text-min{
            left: 0px;
          }
          .value-text-max {
            right: 0px;
          }

          @keyframes pulse {
            0%   { opacity: 1; transform: scale(1); }
            50%  { opacity: 0.7; transform: scale(1.1); }
            100% { opacity: 1; transform: scale(1); }
          }
          
          @keyframes spin {
            0%   { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
          }

          @keyframes spin-in {
            from { transform: rotate(0deg); }
            to   { transform: rotate(360deg); }
          }

          @keyframes spin-out {
            from { transform: rotate(0deg); }
            to   { transform: rotate(360deg); }
          }
        </style>
        
        <ha-card>
          <div class="reset-overlay">
            <div class="reset-text">
              <span>Device is restarting…</span>
            </div>
          </div>
          <div class="confirm-overlay">
            <div class="confirm-box">
              <div class="confirm-text">Are you sure you want to restart the device?</div>
              <div class="confirm-actions">
                <button class="confirm-cancel" type="button">Cancel</button>
                <button class="confirm-ok" type="button">OK</button>
              </div>
            </div>
          </div>
          <div class="gauge-wrapper">
            <div class="mask">
              <div class="semi-circle"></div>
              <div class="semi-circle--mask">
                <div class="needle"></div>
                <div class="needle-bottom-circle"></div>
              </div>
            </div>
            <div class="graduations"></div>
            <div class="value-text">-</div>
            <div class="value-text-min"></div>
            <div class="value-text-max"></div>
          </div>
          
          <div class="power-button" id="powerButton" title="Power">
            <ha-icon icon="mdi:power"></ha-icon>
          </div>
          <div class="restart-button" id="restartButton" title="Restart device">
            <ha-icon icon="mdi:refresh"></ha-icon>
          </div>
          <div class="animated-fan">
            <ha-icon icon="mdi:fan" id="animated-fan-icon"></ha-icon>
            <div class="s-values" id="outGear"></div>
          </div>
          <div class="jafpng">
            <img src="/local/community/jaf-voltage-regulator-card/images/jaf22014.png" alt="JAF22014">
          </div>
          
          <div class="sensor-values-grid">
            <div class="sensor-box">
              <div class="icon-wrapper">
                <ha-icon icon="mdi:thermometer-low" id="tempLowIcon"></ha-icon>
              </div>
              <div class="text-block">
                <label>Temp Low Limit</label>
                <div class="s-values" id="tempLow">-</div>
              </div>
            </div>
            
            <div class="sensor-box">
              <div class="icon-wrapper">
                <ha-icon icon="mdi:thermometer-high" id="tempHighIcon"></ha-icon>
              </div>
              <div class="text-block">
                <label>Temp High Limit</label>
                <div class="s-values" id="tempHigh">-</div>
              </div>
            </div>
            
            <div class="sensor-box">
              <div class="icon-wrapper">
                <ha-icon icon="mdi:fan" id="outLowIcon"></ha-icon>
              </div>
              <div class="text-block">
                <label>Gear Low Limit</label>
                <div class="s-values" id="outLow">-</div>
              </div>
            </div>
            <div class="sensor-box">
              <div class="icon-wrapper">
                <ha-icon icon="mdi:wrench" id="outCalIcon"></ha-icon>
              </div>
              <div class="text-block">
                <label>Output calibration</label>
                <div class="s-values" id="outCal">-</div>
              </div>
            </div>
            <div class="sensor-box">
              <div class="icon-wrapper">
                <ha-icon icon="mdi:swap-vertical" id="tempControlIcon"></ha-icon>
              </div>
              <div class="text-block">
                <label>Temp control logic</label>
                <div class="s-values" id="tempControl">-</div>
              </div>
            </div>
            <div class="sensor-box">
              <div class="icon-wrapper">
                <ha-icon icon="mdi:cog" id="workModeIcon"></ha-icon>
              </div>
              <div class="text-block">
                <label>Working mode</label>
                <div class="s-values" id="workMode">-</div>
              </div>
            </div>
          </div>
        </ha-card>
      `;
      
      this._cacheElements();
      this._setupEventListeners();
      const version = this._config.device_version || '1.0';
      if (version === '1.0') {
        this._elements.powerButton.classList.add('on');
        this._elements.powerButton.style.background = 'rgba(76, 175, 80, 0.2)';
      } else {
        // Poți seta starea inițială după caz
        this._elements.powerButton.classList.add('on');
        this._elements.powerButton.style.background = 'rgba(76, 175, 80, 0.2)';
      }
    }
  
    _cacheElements() {
      this._elements = {
        gaugeMask: this.querySelector('.semi-circle--mask'),
        valueText: this.querySelector('.value-text'),
        outLow: this.querySelector('#outLow'),
        tempLow: this.querySelector('#tempLow'),
        tempHigh: this.querySelector('#tempHigh'),
        outCal: this.querySelector('#outCal'),
        tempControl: this.querySelector('#tempControl'),
        workMode: this.querySelector('#workMode'),
        outGear: this.querySelector('#outGear'),
        outLowIcon: this.querySelector('#outLowIcon'),
        tempLowIcon: this.querySelector('#tempLowIcon'),
        tempHighIcon: this.querySelector('#tempHighIcon'),
        outCalIcon: this.querySelector('#outCalIcon'),
        tempControlIcon: this.querySelector('#tempControlIcon'),
        workModeIcon: this.querySelector('#workModeIcon'),
        animFanIcon: this.querySelector('#animated-fan-icon'),
        gaugeWrapper: this.querySelector('.gauge-wrapper'),
        animatedFan: this.querySelector('.animated-fan'),
        powerButton: this.querySelector('#powerButton'),
        resetButton: this.querySelector('#restartButton'),
        graduations: this.querySelector('.graduations'),
        value_text_min: this.querySelector('.value-text-min'),
        value_text_max: this.querySelector('.value-text-max'),
        semiCircle: this.querySelector('.semi-circle'),
        confirmOverlay: this.querySelector('.confirm-overlay'),
        confirmOk: this.querySelector('.confirm-ok'),
        confirmCancel: this.querySelector('.confirm-cancel')
      };
    }
  
    _setupEventListeners() {
      const bindMoreInfo = (element, entityId) => {
        if (!element || !entityId) return;
        
        element.style.cursor = 'pointer';
        element.addEventListener('click', () => {
          this.dispatchEvent(new CustomEvent('hass-more-info', {
            bubbles: true,
            composed: true,
            detail: { entityId }
          }));
        });
      };
      if (this._config) {
        bindMoreInfo(this._elements.gaugeWrapper, this._config.entity);
        bindMoreInfo(this._elements.outLow, this._config.output_low_limit);
        bindMoreInfo(this._elements.tempLow, this._config.temp_low_limit);
        bindMoreInfo(this._elements.tempHigh, this._config.temp_high_limit);
        bindMoreInfo(this._elements.animatedFan, this._config.output_gear);
        bindMoreInfo(this._elements.outCal, this._config.output_calibration);
        bindMoreInfo(this._elements.tempControl, this._config.temp_control_logic);
        bindMoreInfo(this._elements.workMode, this._config.work_mode);
      }
      const version = this._config.device_version || '1.0';
      if (version === '2.0') {
        this._elements.powerButton.addEventListener('click', () => {
          this._togglePower();
        });
      } else {
        // Pentru versiunea 1.0, dezactivează click-ul
        this._elements.powerButton.classList.add('disabled');
      }
      const restartBtn = this.querySelector('#restartButton');
      if (restartBtn) {
        restartBtn.addEventListener('click', () => {
          this._showResetConfirm();
        });
      }
      if (this._elements.confirmOk) {
        this._elements.confirmOk.addEventListener('click', () => {
          this._hideResetConfirm();
          this._sendResetCommand();
        });
      }
      if (this._elements.confirmCancel) {
        this._elements.confirmCancel.addEventListener('click', () => {
          this._hideResetConfirm();
        });
      }
    }

    _showResetConfirm() {
      if (this._elements.confirmOverlay) {
        this._elements.confirmOverlay.style.display = 'flex';
      }
    }

    _hideResetConfirm() {
      if (this._elements.confirmOverlay) {
        this._elements.confirmOverlay.style.display = 'none';
      }
    }

    _togglePower() {
      const btn = this._elements.powerButton;
      const isOn = btn.classList.contains('on');
    
      if (isOn) {
        btn.classList.remove('on');
        btn.classList.add('off');
        btn.style.background = 'rgba(244, 67, 54, 0.2)'; // roșu
        // Trimite aici eventul de oprire dacă vrei
      } else {
        btn.classList.remove('off');
        btn.classList.add('on');
        btn.style.background = 'rgba(76, 175, 80, 0.2)'; // verde
        // Trimite aici eventul de pornire dacă vrei
      }
    }
    
    _sendResetCommand() {
      if (!this._hass) {
        console.log("Nu exista hass");
        return;
      }

      const baseEntity = this._config.entity.replace(/^.*?\./, '').replace('_current_temperature', ''); // scoate domeniul
      const resetEntity = `button.${baseEntity}_reset`;
      console.log("Send restart device from: ", resetEntity);

      this._hass.callService('button', 'press', {
        entity_id: resetEntity
      });

      // Force the overlay + neutral values on immediately and for a hard
      // minimum duration, driven entirely by this local timer — not by
      // waiting for binary_sensor.jaf_reset_in_progress to round-trip back
      // from Home Assistant, and not by trusting any timestamp attribute to
      // stay in sync with the backend. If the device is still resetting
      // after that minimum, _resetInProgress (from the real entity state)
      // keeps the overlay up regardless — this only guarantees a floor.
      this._forceResetOverlayFor(3000);
    }

    _forceResetOverlayFor(minMs) {
      this._resetOverlayForcedUntil = Date.now() + minMs;
      this._applyOverlayState();

      if (this._resetForceTimer) {
        clearTimeout(this._resetForceTimer);
      }
      this._resetForceTimer = setTimeout(() => {
        this._resetForceTimer = null;
        this._applyOverlayState();
      }, minMs);
    }

    _updateOverlay(resetState) {
      this._applyOverlayState();
    }

    _applyOverlayState() {
      const overlay = this.querySelector('.reset-overlay');
      if (!overlay) return;

      const forced = this._resetOverlayForcedUntil && Date.now() < this._resetOverlayForcedUntil;
      const show = this._resetInProgress || forced;

      overlay.style.display = show ? 'flex' : 'none';
      if (show) {
        this._setNeutralValues();
      }
    }

    _setNeutralValues() {
      const neutralText = '-';
    
      this._elements.valueText.textContent = neutralText;
      this._elements.gaugeMask.style.transform = 'rotate(0deg)';
      this._elements.outLow.textContent = neutralText;
      this._elements.tempLow.textContent = neutralText;
      this._elements.tempHigh.textContent = neutralText;
      this._elements.outCal.textContent = neutralText;
      this._elements.tempControl.textContent = neutralText;
      this._elements.workMode.textContent = neutralText;
      this._elements.outGear.innerHTML = neutralText;
    
      if (this._elements.animFanIcon) {
        this._elements.animFanIcon.setAttribute("style", "animation: spin-out 3s ease-out;");
      }
    }

    _updateSemiCircle(temp) {
      if (temp >= 20 && temp < 30) {
        this._elements.semiCircle.style.background =
          "linear-gradient(to right, green 0%, green 60%, yellow 100%)";
      } else if (temp >= 30 && temp < 40) {
        this._elements.semiCircle.style.background =
          "linear-gradient(to right, green 0%, yellow 60%, orange 100%)";
      } else if (temp >= 40 && temp < 50) {
        this._elements.semiCircle.style.background =
          "linear-gradient(to right, green 0%, yellow 50%, orange 80%, red 105%)";
      } else if (temp >= 50) {
        this._elements.semiCircle.style.background =
          "linear-gradient(to right, green 0%, yellow 60%, red 100%)";
      }
    }
  
    set hass(hass) {
      if (!this._config || !this._rendered) return;
      this._hass = hass;
      
      const { entity, output_low_limit, temp_low_limit, 
              temp_high_limit, output_gear, 
              temp_control_logic, output_calibration, work_mode } = this._config;

      const resetState = this._hass.states['binary_sensor.jaf_reset_in_progress'];
      this._resetInProgress = resetState && resetState.state === 'on';

      this._updateOverlay(resetState);
      //if(!this._resetInProgress && (this._lastTemp === "-" || this._lastGearVal === "-")){
      //  this._lastTemp = 0;
      //  this._lastGearVal = 0;
      //}

      const state = hass.states[entity];
      if (!state) return;
      
      // Get temperature value
      const temp = parseFloat(state.state) || 0;
      const unit = state.attributes.unit_of_measurement || "°C";
      
      // Only update gauge if temperature changed
      if (temp !== this._lastTemp) {
        this._updateGauge(temp, unit);
        this._lastTemp = temp;
      }
      
      // Get other values
      const getValueWithUnit = eid => {
        const s = hass.states[eid];
        return s ? `${s.state} ${s.attributes.unit_of_measurement || ""}` : "N/A";
      };
      
      const getIcon = eid => {
        const s = hass.states[eid];
        return s?.attributes.icon || "mdi:alert-circle";
      };
      
      // Update sensor values only if changed
      if (this._elements.outLow.textContent !== getValueWithUnit(output_low_limit)) {
        this._elements.outLow.textContent = getValueWithUnit(output_low_limit);
        this._elements.outLowIcon.setAttribute('icon', getIcon(output_low_limit));
      }
      
      if (this._elements.tempLow.textContent !== getValueWithUnit(temp_low_limit)) {
        this._elements.tempLow.textContent = getValueWithUnit(temp_low_limit);
        this._elements.tempLowIcon.setAttribute('icon', getIcon(temp_low_limit));
      }
      
      if (this._elements.tempHigh.textContent !== getValueWithUnit(temp_high_limit)) {
        this._elements.tempHigh.textContent = getValueWithUnit(temp_high_limit);
        this._elements.tempHighIcon.setAttribute('icon', getIcon(temp_high_limit));
      }

      if (this._elements.outCal.textContent !== getValueWithUnit(output_calibration)) {
        this._elements.outCal.textContent = getValueWithUnit(output_calibration);
        this._elements.outCalIcon.setAttribute('icon', getIcon(output_calibration));
      }

      if (this._elements.tempControl.textContent !== getValueWithUnit(temp_control_logic)) {
        this._elements.tempControl.textContent = getValueWithUnit(temp_control_logic);
        this._elements.tempControlIcon.setAttribute('icon', getIcon(temp_control_logic));
      }

      if (this._elements.workMode.textContent !== getValueWithUnit(work_mode)) {
        this._elements.workMode.textContent = getValueWithUnit(work_mode);
        this._elements.workModeIcon.setAttribute('icon', getIcon(work_mode));
      }
      
      // Update fan display and animation
      const gV = hass.states[output_gear]?.state || "0";
      const gearVal = parseFloat(gV) || 0;
      this._updateFanDisplay(gearVal, output_gear, hass);
    }

    _updateGauge(temp, unit) {
      const absoluteMin = 2;
      const absoluteMax = 98;
    
      let min = 2;
      let maxInitial = 98; //(aici se poate schimba cu cat vrei tu sa apara)
    
      let max = maxInitial;

      if (temp > maxInitial) {
          // calculează următorul multiplu de 10 >= temp
          let nextMultipleOf10 = Math.ceil(temp / 10) * 10;

          // dar minim trebuie să fie cel puțin maxInitial + 10
          nextMultipleOf10 = Math.max(nextMultipleOf10, maxInitial + 10);

          // și să nu depășească absoluteMax
          max = Math.min(nextMultipleOf10, absoluteMax);
      }
    
      /*
      if (temp > 2) {
        min = Math.max(2, absoluteMin);
      }
    
      if (temp < min) {
        min = Math.max(temp - 10, absoluteMin);
      }
      */
    
      const range = Math.max(max - min, 1);
      const angle = Math.min(Math.max(((temp - min) / range) * 180, 0), 180);
    
      if (this._elements.gaugeMask) {
        this._elements.gaugeMask.style.transform = `rotate(${angle}deg)`;
      }
    
      if (this._elements.valueText) {
        this._elements.valueText.textContent = `${temp.toFixed(1)} ${unit}`;
      }
      this._elements.value_text_min.innerHTML = min + unit;
      this._elements.value_text_max.innerHTML = max + unit;
      //this._drawGraduations(min, max);
      
      //this._updateSemiCircle(temp);
    }

    _drawGraduations(min, max) {
      const container = this._elements.graduations;
      container.innerHTML = ''; // curăță vechile liniute
    
      const steps = 10; // câte diviziuni mari
      const subSteps = 5; // între ele câte subdiviziuni
    
      const totalSteps = steps * subSteps;
    
      for (let i = 0; i <= totalSteps; i++) {
        const tick = document.createElement('div');
        tick.classList.add('tick');
    
        // tip de linie
        if (i % subSteps === 0) {
          tick.classList.add('major');
        } else if (i % (subSteps / 2) === 0) {
          tick.classList.add('medium');
        }
    
        const percent = i / totalSteps;
        const angle = percent * 180;
    
        tick.style.transform = `rotate(${angle}deg) translateY(-50%)`;
    
        container.appendChild(tick);
      }
    }
  
    _updateGaugeOld(temp, unit) {
      const max = 98;
      const angle = Math.min((temp / max) * 180, 180);
      
      if (this._elements.gaugeMask) {
        this._elements.gaugeMask.style.transform = `rotate(${angle}deg)`;
      }
      
      if (this._elements.valueText) {
        this._elements.valueText.textContent = `${temp.toFixed(1)} ${unit}`;
      }
    }
  
    _updateFanDisplay(gearVal, outputGearEntity, hass) {
      // Skip if value hasn't changed
      if (gearVal === this._lastGearVal) return;
      
      this._lastGearVal = gearVal;
      
      let displayText;
      if (gearVal === 0) {
        const state = hass.states[outputGearEntity];
        displayText = state ? `${state.state} ${state.attributes.unit_of_measurement || ""}` : "0%";
      } else {
        const rot = this._fanMaxRotation * gearVal / 100;
        const afl = (this._fanMaxAirFlow * Math.pow(rot / 2600, 3)).toFixed(2);
        displayText = `${gearVal}%<br>≃ ${rot} RPM<br>≃ ${afl} CFM`;
      }
      
      if (this._elements.outGear) {
        this._elements.outGear.innerHTML = displayText;
      }
      
      // Update fan animation
      if (this._elements.animFanIcon) {
        //this._elements.animFanIcon.style.animation = 'none';
        //void this._elements.animFanIcon.offsetHeight; // Trigger reflow
        
        if (gearVal === 0) {
          this._elements.animFanIcon.setAttribute("style", "animation: spin-out 3s ease-out;");
        } else {
          var val = Math.max(10, Math.min(gearVal, 100));
          let speed = (-0.007777 * val + 1.07777).toFixed(3);
          //const speed = Math.max(0.5, 2 - (gearVal / 50));
          this._elements.animFanIcon.setAttribute("style", `animation: spin-in 1.2s ease-in forwards, spin ${speed}s linear infinite 1.2s;`);
        }
      }
    }
  
    getCardSize() {
      return 3;
    }
  
    static getConfigForm() {
      return {
        schema: JAF_CARD_SCHEMA,
        computeLabel: (schema) => JAF_CARD_FIELD_LABELS[schema.name] || schema.name,
      };
    }

    static getStubConfig(hass) {
      const entities = Object.keys(hass.states);
      const findEntity = partial => 
        entities.find(eid => eid.toLowerCase().includes(partial.toLowerCase())) || "";
      
      return {
        type: "custom:jaf-voltage-regulator-card",
        entity: findEntity("temperature"),
        output_low_limit: findEntity("output_low"),
        temp_low_limit: findEntity("temp_low"),
        temp_high_limit: findEntity("temp_high"),
        output_gear: findEntity("fan_speed"),
        temp_control_logic: findEntity("temp_control_logic"),
        work_mode: findEntity("work_mode")
      };
    }
  }
  
  customElements.define('jaf-voltage-regulator-card', JAFVoltageRegulatorCard);
  
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "jaf-voltage-regulator-card",
    name: "JAF Voltage Regulator",
    description: "Custom card for JAF Voltage Regulator integration.",
    preview: true
  });