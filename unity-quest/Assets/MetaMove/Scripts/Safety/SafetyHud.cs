using UnityEngine;
using TMPro;
using UnityEngine.UI;
using Unity.Robotics.ROSTCPConnector;
using RosMessageTypes.Std;

namespace MetaMove.Safety
{
    // Minimal safety HUD: three readouts — Connection, Distance (m), Speed (%).
    //
    // Two modes:
    //  * ROS mode (useRos = true): publishes nearest distance on
    //    /quest/min_distance and reads the real robot speed factor back from
    //    /robot/speed_factor (distance_speed_scaler). "Connection" = heartbeat.
    //  * Local mode (useRos = false): fully digital demo, no network. Reads
    //    Distance + Factor from a ProximitySpeedController. "Connection" shows
    //    "DIGITAL".
    public class SafetyHud : MonoBehaviour
    {
        [Header("Robot base (QR anchor)")]
        public Transform robotBase;
        public string robotBaseTag = "";

        [Header("Human tracked points (nearest wins)")]
        public Transform[] humanPoints;

        [Header("HUD readouts")]
        public TMP_Text connectedText;
        public TMP_Text distanceText;
        public TMP_Text speedText;

        [Header("Distance color thresholds (m)")]
        public float warnDist = 1.6f;
        public float dangerDist = 1.1f;

        [Header("HUD speed % — local fallback mapping (mirrors the ROS scaler)")]
        [Tooltip("Distance (m) at/below which the HUD shows 0 % (freeze).")]
        public float speedDistNear = 1.1f;
        [Tooltip("Distance (m) at/above which the HUD shows 100 %.")]
        public float speedDistFar = 2.5f;

        [Header("Speed bar")]
        [Tooltip("Draw a bar under the HUD whose fill is the current speed factor - the scaling is easier to read than the number.")]
        public bool showSpeedBar = true;
        [Tooltip("Bar under the readouts (true) or above them.")]
        public bool speedBarBelow = true;
        public float speedBarHeight = 40f;
        [Tooltip("User-set speed ceiling; the bar marks it and the local fallback scales by it.")]
        public MaxSpeedControl maxSpeedControl;

        [Header("bHaptics proximity (AUTO mode)")]
        [Tooltip("In AUTO mode, pulse ALL fingers like a parking sensor — faster the closer the human is.")]
        public bool hapticProximity = true;
        [Tooltip("Pulse gap (s) when the human is far — slow beeps.")]
        public float pulseIntervalFar = 0.6f;
        [Tooltip("Pulse gap (s) when closest — fast beeps.")]
        public float pulseIntervalNear = 0.08f;
        [Range(5, 200)] public int pulseMs = 50;
        float _lastHaptic;

        [Header("Mode")]
        [Tooltip("On = ROS (publish distance, read speed from /robot/speed_factor). Off = local digital demo.")]
        public bool useRos = true;
        [Tooltip("Local digital demo: read Distance + Factor from this controller instead of ROS.")]
        public ProximitySpeedController localController;
        [Tooltip("Optional: show AUTO/MANUAL in the Connection field (local demo).")]
        public DemoModeSwitch modeSwitch;
        [Tooltip("Optional: shows the current speed-scaling mode (AUTO/MANUAL) in the Speed readout.")]
        public ScalingModeToggle scalingMode;
        [Tooltip("Optional: when the QR anchor spawns the robot, point robotBase at it (distance = head -> QR-anchored robot).")]
        public QrAnchorCalibrator calibrator;

        [Header("ROS")]
        public string distanceTopic = "/quest/min_distance";
        public string speedTopic = "/robot/speed_factor";
        [Range(5f, 60f)] public float publishHz = 20f;
        public float connectedTimeout = 2f;
        [Tooltip("Withhold the distance while the headset is not worn, head tracking is lost or the app is not focused, so the ROS scaler stops the robot. Off only for bench tests without a headset runtime.")]
        public bool requireUserPresence = true;

        bool _hasFocus = true;
        bool _appPaused;
        bool _lastAllow = true;

        void OnApplicationFocus(bool focus) => _hasFocus = focus;
        void OnApplicationPause(bool paused) => _appPaused = paused;

        RectTransform _barFill;
        RectTransform _barMax;
        Image _barFillImg;
        TMP_Text _barText;

        ROSConnection _ros;
        bool _registered;
        float _lastPublish;
        float _speedFactor;       // 0..1 from ROS
        float _lastSpeedMsgTime = -999f;

        static readonly Color Green = new Color(0.25f, 0.9f, 0.35f);
        static readonly Color Orange = new Color(1f, 0.6f, 0f);
        static readonly Color Red = new Color(0.95f, 0.25f, 0.25f);
        static readonly Color Gray = new Color(0.55f, 0.6f, 0.66f);

        void OnEnable()
        {
            if ((humanPoints == null || humanPoints.Length == 0) && Camera.main != null)
                humanPoints = new[] { Camera.main.transform };

            if (calibrator != null) calibrator.onAnchorSpawned.AddListener(SetRobotBase);

            if (useRos)
            {
                _ros = ROSConnection.GetOrCreateInstance();
                _ros.RegisterPublisher<Float32Msg>(distanceTopic);
                _ros.Subscribe<Float32Msg>(speedTopic, OnSpeed);
                _registered = true;
            }
        }

        void OnDisable()
        {
            _registered = false;
            if (calibrator != null) calibrator.onAnchorSpawned.RemoveListener(SetRobotBase);
        }

        // Wire this to QrAnchorCalibrator.onAnchorSpawned (UnityEvent<GameObject>).
        public void SetRobotBase(GameObject go)
        {
            if (go != null) robotBase = go.transform;
        }

        void OnSpeed(Float32Msg msg)
        {
            _speedFactor = Mathf.Clamp01(msg.data);
            _lastSpeedMsgTime = Time.unscaledTime;
        }

        Transform ResolveBase()
        {
            if (robotBase != null) return robotBase;
            if (!string.IsNullOrEmpty(robotBaseTag))
            {
                var go = GameObject.FindWithTag(robotBaseTag);
                if (go != null) robotBase = go.transform;
            }
            return robotBase;
        }

        float ComputeDistance()
        {
            var rb = ResolveBase();
            if (rb == null || humanPoints == null) return -1f;
            float best = float.MaxValue;
            foreach (var p in humanPoints)
            {
                if (p == null) continue;
                float d = Vector3.Distance(p.position, rb.position);
                if (d < best) best = d;
            }
            return best < float.MaxValue ? best : -1f;
        }

        // Distance -> speed factor, same banding as distance_speed_scaler
        // (d <= near -> 0, d >= far -> 1, linear between).
        float LocalSpeedFactor(float d)
        {
            if (d < 0f) return 0f;
            if (d <= speedDistNear) return 0f;
            if (d >= speedDistFar) return 1f;
            return (d - speedDistNear) / Mathf.Max(1e-4f, speedDistFar - speedDistNear);
        }

        void Update()
        {
            bool local = !useRos && localController != null;

            // --- distance ---
            float dist = local ? localController.Distance : ComputeDistance();

            // --- connection: real ROS link state ---
            // Local mode never touches ROS: GetOrCreateInstance would spin up a connection
            // thread that retries the endpoint forever.
            if (_ros == null && useRos) _ros = ROSConnection.GetOrCreateInstance();
            bool connected = _ros != null && _ros.HasConnectionThread && !_ros.HasConnectionError;
            string connText = connected ? "CONNECTED" : "NOT CONNECTED";

            // --- speed factor ---
            // Prefer the real /robot/speed_factor; if it isn't arriving (ROS-TCP
            // subscription glitch), fall back to a local distance-based estimate
            // that mirrors the scaler, so the HUD % still works.
            float speedFactor;
            if (local)
                speedFactor = localController.Factor;
            else
            {
                bool gotRecentRos = (Time.unscaledTime - _lastSpeedMsgTime) < 1f;
                speedFactor = gotRecentRos ? _speedFactor : LocalSpeedFactor(dist) * MaxSpeedValue;
            }

            // --- render ---
            if (connectedText != null)
            {
                connectedText.text = connText;
                connectedText.color = connected ? Green : Red;
            }
            if (distanceText != null)
            {
                if (dist < 0f) { distanceText.text = "-- m"; distanceText.color = Gray; }
                else
                {
                    distanceText.text = $"{dist:0.00} m";
                    distanceText.color = dist <= dangerDist ? Red : dist <= warnDist ? Orange : Green;
                }
            }
            if (speedText != null)
            {
                bool show = connected || !useRos;
                int pct = Mathf.RoundToInt(Mathf.Clamp01(speedFactor) * 100f);
                string mode = scalingMode != null ? (scalingMode.ScalingEnabled ? "AUTO " : "MANUELL ") : "";
                string pctTxt = show ? $"{pct} %" : "-- %";
                speedText.text = mode + pctTxt;
                speedText.color = !show ? Gray : pct <= 0 ? Red : pct < 50 ? Orange : Green;
            }

            UpdateSpeedBar(speedFactor, connected || !useRos);

            // --- bHaptics proximity (AUTO): parking-sensor pulse on ALL fingers, faster when nearer ---
            if (hapticProximity && scalingMode != null && scalingMode.ScalingEnabled && dist >= 0f)
            {
                float closeness = 1f - LocalSpeedFactor(dist);   // 0 = far, 1 = nearest
                if (closeness > 0.05f)
                {
                    float interval = Mathf.Lerp(pulseIntervalFar, pulseIntervalNear, closeness);
                    if (Time.unscaledTime - _lastHaptic >= interval)
                    {
                        _lastHaptic = Time.unscaledTime;
                        int inten = Mathf.RoundToInt(Mathf.Lerp(45f, 90f, closeness));
                        MetaMove.Haptics.BHapticsAdapter.Instance?.PulseAll(
                            MetaMove.Haptics.BHapticsAdapter.Glove.Both, inten, pulseMs);
                    }
                }
            }

            // --- publish distance (ROS mode only) ---
            if (!useRos || !_registered || dist < 0f) return;
            // A headset lying on the table still has a (frozen or wrong) head pose and
            // the app may keep running for a while: that distance must not keep the
            // robot going. No reading -> the scaler's stale timeout stops the robot.
            bool allow = DistancePublishGate.Allow(
                OVRPlugin.initialized && OVRManager.isHmdPresent,
                OVRPlugin.userPresent,
                OVRPlugin.GetNodePositionTracked(OVRPlugin.Node.Head),
                Application.isEditor || (_hasFocus && !_appPaused),
                requireUserPresence);
            if (allow != _lastAllow)
            {
                _lastAllow = allow;
                Debug.Log(allow ? "[SafetyHud] headset worn + tracked - distance published again"
                                : "[SafetyHud] headset off / tracking lost / app not focused - distance withheld, robot stops");
            }
            if (!allow) return;
            float dt = 1f / Mathf.Max(1f, publishHz);
            if (Time.unscaledTime - _lastPublish < dt) return;
            _ros.Publish(distanceTopic, new Float32Msg(dist));
            _lastPublish = Time.unscaledTime;
        }
    
        void Start()
        {
            if (maxSpeedControl == null) maxSpeedControl = FindFirstObjectByType<MaxSpeedControl>();
            if (showSpeedBar) BuildSpeedBar();
        }

        // A second world-space panel directly above the HUD canvas (the poke buttons float
        // in front of its lower edge and would hide a bar there), so the authored
        // three-column layout stays untouched: track, fill (= speed factor), label.
        void BuildSpeedBar()
        {
            var hudCanvas = speedText != null ? speedText.canvas : null;
            if (hudCanvas == null) return;
            var hudRt = (RectTransform)hudCanvas.transform;

            // Rebuild instead of adding a second one when the bar is baked into the scene.
            var old = hudRt.parent.Find("SpeedBar");
            if (old != null)
            {
                old.name = "SpeedBar (old)";
                if (Application.isPlaying) Destroy(old.gameObject); else DestroyImmediate(old.gameObject);
            }

            var go = new GameObject("SpeedBar", typeof(RectTransform), typeof(Canvas));
            go.transform.SetParent(hudRt.parent, false);
            go.GetComponent<Canvas>().renderMode = RenderMode.WorldSpace;
            var rt = (RectTransform)go.transform;
            rt.sizeDelta = new Vector2(hudRt.sizeDelta.x * 0.8f, speedBarHeight);
            rt.localScale = hudRt.localScale;
            rt.localRotation = hudRt.localRotation;
            float gap = 8f;
            rt.localPosition = hudRt.localPosition + hudRt.localRotation *
                new Vector3(0f, (speedBarBelow ? -1f : 1f) * ((hudRt.sizeDelta.y + rt.sizeDelta.y) * 0.5f + gap), 0f)
                * hudRt.localScale.y;

            var bg = Rect(rt, "BG", Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero);
            bg.gameObject.AddComponent<Image>().color = new Color(0.04f, 0.07f, 0.12f, 0.82f);
            var track = Rect(rt, "Track", new Vector2(0, 0), new Vector2(1, 1), new Vector2(10, 8), new Vector2(-10, -8));
            track.gameObject.AddComponent<Image>().color = new Color(0.16f, 0.2f, 0.26f, 1f);
            _barFill = Rect(track, "Fill", new Vector2(0, 0), new Vector2(0, 1), Vector2.zero, Vector2.zero);
            _barFillImg = _barFill.gameObject.AddComponent<Image>();
            _barMax = Rect(track, "MaxMarker", new Vector2(0, 0), new Vector2(0, 1), new Vector2(-2, -6), new Vector2(2, 6));
            _barMax.gameObject.AddComponent<Image>().color = Color.white;
            var label = Rect(track, "Label", Vector2.zero, Vector2.one, new Vector2(12, 0), new Vector2(-12, 0));
            _barText = label.gameObject.AddComponent<TextMeshProUGUI>();
            _barText.fontSize = 17f;
            _barText.fontStyle = FontStyles.Bold;
            _barText.alignment = TextAlignmentOptions.MidlineLeft;
            _barText.color = Color.white;
        }

        float MaxSpeedValue => maxSpeedControl != null ? maxSpeedControl.MaxSpeed : 1f;

        void UpdateSpeedBar(float factor, bool show)
        {
            if (_barFill == null) return;
            float f = show ? Mathf.Clamp01(factor) : 0f;
            _barFill.anchorMax = new Vector2(f, 1f);
            int pct = Mathf.RoundToInt(f * 100f);
            _barFillImg.color = !show ? Gray : pct <= 0 ? Red : pct < 50 ? Orange : Green;
            float m = MaxSpeedValue;
            _barMax.anchorMin = new Vector2(m, 0f);
            _barMax.anchorMax = new Vector2(m, 1f);
            string maxTxt = $"MAX {Mathf.RoundToInt(m * 100f)} %";
            _barText.text = !show ? $"ROBOT SPEED --  |  {maxTxt}"
                          : pct <= 0 ? $"ROBOT STOPPED  |  {maxTxt}"
                          : $"ROBOT SPEED {pct} %  |  {maxTxt}";
        }

        static RectTransform Rect(RectTransform parent, string name, Vector2 aMin, Vector2 aMax, Vector2 oMin, Vector2 oMax)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            var r = (RectTransform)go.transform;
            r.anchorMin = aMin; r.anchorMax = aMax; r.offsetMin = oMin; r.offsetMax = oMax;
            return r;
        }
    }

    // Pure decision whether the headset distance may be published (tested outside Unity).
    public static class DistancePublishGate
    {
        // runtimeReady: an OVR runtime that can tell presence/tracking (false in the
        // Editor without Link - there is nobody wearing anything to judge).
        public static bool Allow(bool runtimeReady, bool userPresent, bool headTracked,
                                 bool appActive, bool requirePresence = true)
        {
            if (!requirePresence) return true;
            if (!appActive) return false;
            if (!runtimeReady) return true;
            return userPresent && headTracked;
        }
    }
}
