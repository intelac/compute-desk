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

import java.util.List;
import java.util.Optional;

/** Client inbound gate, registered after the contract gate and before routing. */
public final class NotionalLimitPlugin implements Plugin {
    @Override
    public String name() {
        return "notional-limit";
    }

    @Override
    public List<String> inject() {
        return List.of("transport");
    }

    @Override
    public void apply(Context ctx) {
        Transport transport = ctx.get("transport");
        ctx.onGate(TransportEvents.MESSAGE_INBOUND, Scope.client(ContractGatePlugin.CLIENT),
                (Events.Gate<TransportEvents.InFlight>) (flight, next) -> {
                    FixMessage order = flight.message();
                    String symbol = order.get(FixTags.SYMBOL);
                    if (!"D".equals(order.msgType()) || symbol == null || !symbol.startsWith("GPU-")) {
                        return next.apply(flight);
                    }
                    Optional<String> why = NotionalLimit.refusal(order.get(FixTags.ORDER_QTY), order.get(FixTags.PRICE));
                    if (why.isEmpty()) {
                        return next.apply(flight);
                    }
                    OutboundPath.toClient(ctx, transport, flight.clientId(), flight.sessionId(),
                            ContractGatePlugin.rejection(order, why.get()));
                    return flight.reject(why.get());
                });
    }
}
