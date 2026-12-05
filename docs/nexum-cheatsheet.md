# NEXUM API cheatsheet for Compute Desk

Everything here was compiled and run against nexum-core 0.1.0-SNAPSHOT
(https://github.com/intelac/nexum-fix). Use these exact names. For anything
else, grep `~/projects/nexum-fix/nexum/src/main/java` rather than guessing.

## Where a desk plugin goes

`product/src/main/java/desk/DeskMain.java` → `plugins()` returns the list of
desk plugins. Add yours there: `return List.of(new ContractGatePlugin());`

The fund is client id `FUND_X` (see `config/desk.yaml`). Orders arrive as
NewOrderSingle, `msgType()` `"D"`.

## A gate that refuses an order and tells the fund why (verified)

```java
package desk;

import io.nexum.core.Context;
import io.nexum.core.Events;
import io.nexum.core.Plugin;
import io.nexum.core.Scope;
import io.nexum.message.FixMessage;
import io.nexum.message.FixTags;
import io.nexum.routing.OutboundPath;
import io.nexum.transport.Transport;
import io.nexum.transport.TransportEvents;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Refuses new orders for symbol "BLOCKED" and tells the fund why. */
public final class ExampleGatePlugin implements Plugin {

    static final String CLIENT = "FUND_X";   // the client id in config/desk.yaml

    @Override
    public String name() {
        return "example-gate";
    }

    @Override
    public List<String> inject() {
        return List.of("transport");          // makes the transport load first
    }

    @Override
    public void apply(Context ctx) {
        Transport transport = ctx.get("transport");
        ctx.onGate(TransportEvents.MESSAGE_INBOUND, Scope.client(CLIENT),
                (Events.Gate<TransportEvents.InFlight>) (flight, next) -> {
                    FixMessage msg = flight.message();
                    if (!"D".equals(msg.msgType())) {          // only NewOrderSingle
                        return next.apply(flight);
                    }
                    if ("BLOCKED".equals(msg.get(FixTags.SYMBOL))) {
                        String why = "symbol BLOCKED is not tradable";
                        OutboundPath.toClient(ctx, transport, flight.clientId(),
                                flight.sessionId(), rejection(msg, why));
                        return flight.reject(why);
                    }
                    return next.apply(flight);
                });
    }

    /** ExecutionReport 35=8, ExecType 150=8 (Rejected), OrdStatus 39=8. */
    static FixMessage rejection(FixMessage order, String why) {
        Map<Integer, String> f = new LinkedHashMap<>();
        f.put(FixTags.ORDER_ID, "NONE");
        f.put(FixTags.CL_ORD_ID, order.get(FixTags.CL_ORD_ID));
        f.put(FixTags.EXEC_ID, "REJ-" + UUID.randomUUID());
        f.put(FixTags.EXEC_TYPE, "8");
        f.put(FixTags.ORD_STATUS, "8");
        f.put(FixTags.ORD_REJ_REASON, "99");                 // Other
        f.put(FixTags.SYMBOL, order.get(FixTags.SYMBOL));
        f.put(FixTags.SIDE, order.get(FixTags.SIDE));
        f.put(FixTags.ORDER_QTY, order.get(FixTags.ORDER_QTY));
        f.put(FixTags.LEAVES_QTY, "0");
        f.put(FixTags.CUM_QTY, "0");
        f.put(FixTags.AVG_PX, "0");
        f.put(FixTags.TEXT, why);
        return FixMessage.of("8", f);
    }
}
```

What the fund received when this ran:

```
ClOrdID(11)=X-2 OrdStatus(39)=8 ExecType(150)=8 Symbol(55)=BLOCKED
Text(58)=symbol BLOCKED is not tradable
```

## Reading fields

`msg.get(FixTags.SYMBOL)`, `FixTags.ORDER_QTY` (38), `FixTags.PRICE` (44),
`FixTags.ORD_TYPE` (40: "1" market, "2" limit), `FixTags.SIDE` (54). Values are
strings; `get` returns null when the tag is absent. A market order has no 44.

## Testing

Put the rules in a plain class (no engine types) and unit test that. Example
JUnit 5 import: `import static org.junit.jupiter.api.Assertions.*;`.
Use an injectable `java.time.Clock` (or pass today's `LocalDate`) for anything
about "the current quarter", so tests do not depend on today's date.
