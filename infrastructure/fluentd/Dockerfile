FROM fluentd

# Install curl
USER root
RUN apk add --no-cache curl

# Switch back to fluent user if necessary
USER fluent

# Expose the necessary ports
EXPOSE 24224

# Start Fluentd
CMD ["fluentd", "-c", "/fluentd/etc/fluent.conf"]
