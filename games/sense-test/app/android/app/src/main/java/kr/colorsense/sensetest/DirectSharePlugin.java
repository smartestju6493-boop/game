package kr.colorsense.sensetest;

import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.net.Uri;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

/** 카카오톡·문자 앱으로 결과 문구를 바로 보내는 작은 플러그인 */
@CapacitorPlugin(name = "DirectShare")
public class DirectSharePlugin extends Plugin {

    private void launch(PluginCall call, Intent intent) {
        JSObject r = new JSObject();
        try {
            getActivity().startActivity(intent);
            r.put("ok", true);
        } catch (ActivityNotFoundException e) {
            r.put("ok", false);
        }
        call.resolve(r);
    }

    @PluginMethod
    public void kakao(PluginCall call) {
        Intent i = new Intent(Intent.ACTION_SEND);
        i.setType("text/plain");
        i.putExtra(Intent.EXTRA_TEXT, call.getString("text", ""));
        i.setPackage("com.kakao.talk");
        launch(call, i);
    }

    @PluginMethod
    public void sms(PluginCall call) {
        Intent i = new Intent(Intent.ACTION_SENDTO, Uri.parse("smsto:"));
        i.putExtra("sms_body", call.getString("text", ""));
        launch(call, i);
    }
}
