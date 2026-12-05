package desk;

import io.nexum.config.Bootstrap;
import io.nexum.core.Context;
import io.nexum.core.Plugin;
import io.nexum.core.PluginLoader;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.concurrent.CountDownLatch;

/**
 * Runs NEXUM with the Compute Desk plugins mounted.
 *
 * <pre>java -jar product/target/compute-desk.jar config/desk.yaml</pre>
 *
 * NEXUM takes custom plugins programmatically, so the desk's own behaviour is
 * the list in {@link #plugins()}; everything else comes from the YAML.
 */
public final class DeskMain {

    /** The desk's plugins. Each feature the factory builds is added here. */
    static List<Plugin> plugins() {
        // Validate the contract (including quantity and price) before checking its notional.
        return List.of(new ContractGatePlugin(), new NotionalLimitPlugin());
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 1) {
            System.err.println("usage: compute-desk <config.yaml>");
            System.exit(2);
        }
        Path config = Path.of(args[0]);
        Context ctx = new Context();
        PluginLoader loader = Bootstrap.from(Files.readString(config))
                .with(plugins().toArray(Plugin[]::new))
                .start(ctx);
        System.out.println("compute-desk started from " + config.toAbsolutePath()
                + " with " + plugins().size() + " desk plugin(s)");

        CountDownLatch stopped = new CountDownLatch(1);
        Runtime.getRuntime().addShutdownHook(new Thread(() -> {
            try {
                loader.unloadAll();
            } finally {
                stopped.countDown();
            }
        }, "desk-shutdown"));
        stopped.await();
    }
}
