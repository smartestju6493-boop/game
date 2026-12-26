package kr.colorsense.sensetest;

import android.os.Bundle;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(DirectSharePlugin.class);
        super.onCreate(savedInstanceState);
    }
}
