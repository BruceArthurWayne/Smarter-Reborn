"""Test production publisher against a temporary loopback-only Mosquitto instance."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app/backend'))
from mqtt_client import MqttManager, topic_key


def main():
    with socket.socket() as reserve:
        reserve.bind(('127.0.0.1',0))
        port=reserve.getsockname()[1]
    with tempfile.TemporaryDirectory() as d:
        config=Path(d)/'mqtt.conf'
        config.write_text(f"listener {port} 127.0.0.1\nallow_anonymous true\npersistence false\nlog_type all\n")
        broker=subprocess.Popen([os.getenv('MOSQUITTO','mosquitto'),'-c',str(config)],
                                stderr=subprocess.PIPE,stdout=subprocess.DEVNULL,text=True)
        try:
            for line in broker.stderr:
                if ' running' in line: break
            else: raise RuntimeError("broker unavailable")
            client=MqttManager()
            client.configure('127.0.0.1',port)
            device={'ip':'private-test','device_id':'synthetic','last_reachable':1}
            topic=f'homeassistant/binary_sensor/smarter_reborn_{topic_key(device)}/availability/config'
            args=[os.getenv('MOSQUITTO_SUB','mosquitto_sub'),'-h','127.0.0.1','-p',str(port),'-W','4']
            assert client.publish_ha_discovery(device)
            raw=subprocess.check_output(args+['-t',topic,'-C','1'],timeout=6)
            result=json.loads(raw)
            assert result['device_class']=='connectivity' and result['expire_after']>=90
            assert not any(x in raw for x in (b'private-test',b'synthetic',b'command_topic'))
            assert result['value_template']=='{{ value_json.reachable }}'
            sub=subprocess.Popen(args+['-t',result['state_topic'],'-t',result['availability_topic'],'-C','6'],
                                 stdout=subprocess.PIPE,text=True)
            try:
                for line in broker.stderr:
                    if 'Sending SUBACK' in line and 'subscriber_seen' in locals():break
                    if 'Sending SUBACK' in line:subscriber_seen=True
                for value in (1,0,None):
                    assert client.publish_device_state({**device,'last_reachable':value})
                lines=sub.communicate(timeout=6)[0].splitlines()
                assert lines[::2]==['online','online','offline']
                assert [json.loads(s)['reachable'] for s in lines[1::2]]==[result['payload_on'],result['payload_off'],'None']
            finally:
                if sub.poll() is None:sub.kill();sub.wait()
            client._pub.close()
            print('PASS: retained HA discovery, live state and per-device availability via Mosquitto')
        finally:
            broker.terminate()
            broker.wait(timeout=5)


if __name__=='__main__':
    main()
