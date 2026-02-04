using UnityEngine;
using Unity.Robotics.ROSTCPConnector;
using RosMessageTypes.Sensor;

public class JointStateSubscriber : MonoBehaviour
{
    public string topicName = "/joint_states";
    private ArticulationBody[] articulationChain;

    void Start()
    {
        articulationChain = this.GetComponentsInChildren<ArticulationBody>();
        
        // BAŞLANGIÇ AYARLARI (Güçlü Kaslar & Yerçekimsiz Ortam)
        foreach (var joint in articulationChain)
        {
            joint.useGravity = false;
            if (joint.isRoot == false && joint.jointType != ArticulationJointType.FixedJoint)
            {
                var drive = joint.xDrive;
                drive.stiffness = 200000f; 
                drive.damping = 10000f;   
                drive.forceLimit = float.MaxValue;
                joint.xDrive = drive;
            }
        }

        if (articulationChain.Length > 0) articulationChain[0].immovable = true;

        ROSConnection.GetOrCreateInstance().Subscribe<JointStateMsg>(topicName, UpdateJoints);
        Debug.Log("✅ ROS Bağlantısı Başlatıldı. Dinlenen Topic: " + topicName);
    }

    void UpdateJoints(JointStateMsg msg)
    {
        // DEBUG: Mesaj geliyor mu?
        // (Çok spam yapmaması için sadece ilk eklemi yazdıralım veya ara sıra yazdıralım)
        // Ama şimdilik sorunu çözmek için her şeyi görelim.
        
        for (int i = 0; i < msg.name.Length; i++)
        {
            string rosJointName = msg.name[i];
            float rosPosition = (float)msg.position[i];
            bool matchFound = false;

            foreach (var articulation in articulationChain)
            {
                // İsim kontrolü: Unity'deki isim ROS'taki ismi içeriyor mu?
                if (articulation.name.Contains(rosJointName))
                {
                    if (articulation.jointType != ArticulationJointType.FixedJoint)
                    {
                        var drive = articulation.xDrive;
                        float targetAngle = rosPosition * Mathf.Rad2Deg;
                        drive.target = targetAngle;
                        articulation.xDrive = drive;
                        matchFound = true;
                        
                        // Sadece hareket olduğunda log bas (0 değilse)
                        if (Mathf.Abs(targetAngle) > 0.1f)
                           Debug.Log($"🔄 HAREKET: {rosJointName} -> {targetAngle} dereceye gidiyor.");
                    }
                    break; // Eşleşme bulundu, diğer Unity objelerine bakmaya gerek yok
                }
            }
            
            if (!matchFound)
            {
                // Sadece önemli eklemler için hata ver (Tool0, base vb. bazen eşleşmez, sorun değil)
                if (rosJointName.Contains("shoulder") || rosJointName.Contains("elbow") || rosJointName.Contains("wrist"))
                    Debug.LogWarning($"⚠️ EŞLEŞME YOK: ROS '{rosJointName}' isimli bir eklem yolladı ama Unity'de buna uyan parça bulunamadı!");
            }
        }
    }
}