package desk;

import io.nexum.message.FixMessage;
import io.nexum.transport.Transport;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;

/** In-memory transport shared by the client gate tests; never opens a session. */
final class RecordingTransport implements Transport {
    record Sent(String sessionId, FixMessage message) {}

    final List<Sent> sent = new ArrayList<>();

    @Override
    public boolean send(String sessionId, FixMessage message) {
        sent.add(new Sent(sessionId, message));
        return true;
    }

    @Override
    public Set<String> sessions() {
        return Set.of("DESK->FUNDX");
    }

    @Override
    public boolean isLoggedOn(String sessionId) {
        return true;
    }

    @Override
    public SessionStatus status(String sessionId) {
        return new SessionStatus(sessionId, true, 1, 1, "FIX.4.4");
    }

    @Override
    public boolean logon(String sessionId) {
        return true;
    }

    @Override
    public boolean logout(String sessionId, String reason) {
        return true;
    }

    @Override
    public boolean disconnect(String sessionId, String reason) {
        return true;
    }

    @Override
    public boolean reset(String sessionId) {
        return true;
    }

    @Override
    public boolean resequence(String sessionId, Integer nextSender, Integer nextTarget) {
        return true;
    }
}
