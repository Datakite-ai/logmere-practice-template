import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.TreeMap;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Reads an auth log and raises an alert when one source has too many failed logins. */
public class AlertService {

    record FailedLogin(String time, String host, String user, String source) {}

    record Alert(String source, int count, String firstTime, String lastTime) {}

    interface AlertRule {
        Optional<Alert> check(String source, List<FailedLogin> attempts);
    }

    static class ThresholdRule implements AlertRule {
        private final int threshold;

        ThresholdRule(int threshold) {
            this.threshold = threshold;
        }

        @Override
        public Optional<Alert> check(String source, List<FailedLogin> attempts) {
            if (attempts.size() < threshold) {
                return Optional.empty();
            }
            String first = attempts.get(0).time();
            String last = attempts.get(attempts.size() - 1).time();
            return Optional.of(new Alert(source, attempts.size(), first, last));
        }
    }

    static class LogFormatException extends Exception {
        LogFormatException(String message) {
            super(message);
        }
    }

    private static final Pattern FAILED = Pattern.compile(
            "^(\\S+) (\\S+) \\S+: Failed password for (\\S+) from (\\S+) port \\d+.*$");

    static FailedLogin parse(String line) throws LogFormatException {
        Matcher m = FAILED.matcher(line);
        if (!m.matches()) {
            throw new LogFormatException("not a complete failed-login line: " + line);
        }
        return new FailedLogin(m.group(1), m.group(2), m.group(3), m.group(4));
    }

    public static void main(String[] args) throws IOException {
        Path logFile = Path.of(args.length > 0 ? args[0] : "logs/sample.log");
        Map<String, List<FailedLogin>> bySource = new TreeMap<>();
        int lineNumber = 0;
        for (String line : Files.readAllLines(logFile)) {
            lineNumber++;
            if (!line.contains("Failed password")) {
                continue;
            }
            try {
                FailedLogin login = parse(line);
                bySource.computeIfAbsent(login.source(), k -> new ArrayList<>()).add(login);
            } catch (LogFormatException e) {
                System.err.println("Skipped line " + lineNumber + ": " + e.getMessage());
            }
        }

        AlertRule rule = new ThresholdRule(5);
        System.out.println("Checked " + lineNumber + " lines from " + logFile);
        for (var entry : bySource.entrySet()) {
            Optional<Alert> alert = rule.check(entry.getKey(), entry.getValue());
            alert.ifPresentOrElse(
                    a -> System.out.printf("ALERT  %-15s %d failed, %s to %s%n",
                            a.source(), a.count(), a.firstTime(), a.lastTime()),
                    () -> System.out.printf("ok     %-15s %d failed%n",
                            entry.getKey(), entry.getValue().size()));
        }
    }
}
