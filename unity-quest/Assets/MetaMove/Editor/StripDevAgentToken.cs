#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace MetaMove.EditorTools
{
    /// <summary>
    /// Keeps the developer's machine out of the APK. The Meta XR SDK writes the access token and the
    /// network address of the building PC into every player build (DevAgentBuildProcessor, order 1),
    /// even when its AI assistant is off. This runs after it and empties both fields; the SDK puts
    /// its own values back when the build is done.
    /// </summary>
    sealed class StripDevAgentToken : IPreprocessBuildWithReport
    {
        const string AssetPath = "Assets/Resources/DevAgentSettings.asset";

        public int callbackOrder => 1000;

        public void OnPreprocessBuild(BuildReport report)
        {
            var settings = AssetDatabase.LoadMainAssetAtPath(AssetPath);
            if (settings == null) return;

            var so = new SerializedObject(settings);
            foreach (var field in new[] { "accessToken", "serverAddress", "witClientAccessToken" })
            {
                var p = so.FindProperty(field);
                if (p == null) throw new BuildFailedException($"{AssetPath}: field '{field}' not found - did the Meta XR SDK rename it?");
                p.stringValue = "";
            }
            so.ApplyModifiedPropertiesWithoutUndo();
            AssetDatabase.SaveAssetIfDirty(settings);
            Debug.Log("[StripDevAgentToken] access token and address of this PC removed from the build.");
        }
    }
}
#endif
