//+------------------------------------------------------------------+
//|                                              HummingEABridge.mqh |
//|     Portable 2-way JSON bridge for HummingEA via FILE_COMMON     |
//+------------------------------------------------------------------+
#property strict

// Read raw command JSON from MetaTrader 5 FILE_COMMON\hummingea_commands.json
string HummingEA_ReadCommandsJson()
{
   int handle = FileOpen("hummingea_commands.json", FILE_READ | FILE_TXT | FILE_COMMON | FILE_ANSI);
   if(handle == INVALID_HANDLE)
      return "";

   string content = "";
   while(!FileIsEnding(handle))
      content += FileReadString(handle) + "\n";

   FileClose(handle);
   return content;
}

// Write EA acknowledgement to FILE_COMMON\hummingea_ea_ack_<ea_id>.json
bool HummingEA_WriteAck(
   const string ea_id,
   const string action,
   const string state,
   const double daily_realized_pnl_usd
)
{
   string filename = "hummingea_ea_ack_" + ea_id + ".json";
   int handle = FileOpen(filename, FILE_WRITE | FILE_TXT | FILE_COMMON | FILE_ANSI);
   if(handle == INVALID_HANDLE)
      return false;

   string payload = StringFormat(
      "{\n"
      "  \"ea_id\": \"%s\",\n"
      "  \"acknowledged_action\": \"%s\",\n"
      "  \"state\": \"%s\",\n"
      "  \"acked_at_utc\": \"%s\",\n"
      "  \"daily_realized_pnl_usd\": %.2f\n"
      "}\n",
      ea_id,
      action,
      state,
      TimeToString(TimeGMT(), TIME_DATE | TIME_SECONDS),
      daily_realized_pnl_usd
   );

   FileWriteString(handle, payload);
   FileClose(handle);
   return true;
}
