using System.Collections;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    public class ControllerTests
    {
        GameObject floor;
        GameObject beam;
        Bot bot;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            yield return TestWorld.Empty();
            Time.captureFramerate = 50;
            floor = GameObject.CreatePrimitive(PrimitiveType.Cube);
            floor.transform.position = new Vector3(0f, -0.5f, 0f);
            floor.transform.localScale = new Vector3(60f, 1f, 60f);
            bot = new Bot(PlayerFactory.Create(new Vector3(0f, 0.02f, 0f), 0f));
        }

        [TearDown]
        public void TearDown()
        {
            Time.captureFramerate = 0;
            Object.Destroy(bot.Player.gameObject);
            Object.Destroy(floor);
            if (beam != null) Object.Destroy(beam);
        }

        [UnityTest]
        public IEnumerator Walks_At_Walk_Speed()
        {
            yield return bot.Wait(0.2f);
            float start = bot.Player.transform.position.z;
            bot.Input.frame.move = Vector2.up;
            yield return bot.Wait(2f);
            float distance = bot.Player.transform.position.z - start;
            Assert.AreEqual(bot.Player.walkSpeed * 2f, distance, 0.4f);
        }

        [UnityTest]
        public IEnumerator Sprints_Faster_Than_Walking()
        {
            yield return bot.Wait(0.2f);
            float start = bot.Player.transform.position.z;
            bot.Input.frame.move = Vector2.up;
            bot.Input.frame.sprint = true;
            yield return bot.Wait(2f);
            float distance = bot.Player.transform.position.z - start;
            Assert.AreEqual(bot.Player.sprintSpeed * 2f, distance, 0.6f);
        }

        [UnityTest]
        public IEnumerator Stays_Crouched_Under_A_Low_Ceiling()
        {
            beam = GameObject.CreatePrimitive(PrimitiveType.Cube);
            beam.transform.position = new Vector3(0f, 1.55f, 3.5f);
            beam.transform.localScale = new Vector3(4f, 0.5f, 3f);
            yield return bot.Wait(0.2f);

            bot.Input.frame.move = Vector2.up;
            yield return bot.Wait(1.5f);
            Assert.Less(bot.Player.transform.position.z, 2f, "Standing player walked under a 1.3 m ceiling");

            bot.Input.frame.crouch = true;
            yield return bot.Wait(1.2f);
            Assert.IsTrue(bot.Player.IsCrouching);
            Assert.Greater(bot.Player.transform.position.z, 2.3f, "Crouched player did not get under the ceiling");

            bot.Input.frame.crouch = false;
            bot.Input.frame.move = Vector2.zero;
            yield return bot.Wait(0.3f);
            Assert.IsTrue(bot.Player.IsCrouching, "Player stood up into the ceiling");

            bot.Input.frame.move = Vector2.up;
            yield return bot.Wait(2.5f);
            Assert.IsFalse(bot.Player.IsCrouching, "Player stayed crouched after leaving the low ceiling");
        }

        [UnityTest]
        public IEnumerator Look_Turns_Body_And_Clamps_Pitch()
        {
            yield return null;
            bot.Input.frame.look = new Vector2(100f, -5000f);
            yield return null;
            bot.Input.frame.look = Vector2.zero;
            yield return null;
            Assert.AreEqual(100f * bot.Player.lookSensitivity, bot.Player.Yaw, 0.01f);
            Assert.AreEqual(85f, bot.Player.Pitch, 0.01f);
        }
    }
}
