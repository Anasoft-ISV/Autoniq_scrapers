#pip install psycopg2-binary
import psycopg2
import psycopg2.pool
from psycopg2.extras import RealDictCursor, Json
import logging
import json

log = logging.getLogger(__name__)

class Database:
    def __init__(
            self,
            **kwargs
    ) -> None:
        self.dsn = kwargs['dsn'] if 'dsn' in kwargs else None
        self.database = kwargs['database'] if 'database' in kwargs else None
        if self.database == None:
            self.database = kwargs['dbname'] if 'dbname' in kwargs else None
        self.user = kwargs['user'] if 'user' in kwargs else None
        self.password = kwargs['password'] if 'password' in kwargs else None
        self.host = kwargs['host'] if 'host' in kwargs else 'localhost'
        self.port = kwargs['port'] if 'port' in kwargs else 5432
        self.connection = None

    def is_connected(self):
        return self.pool != None

    def connect(self):
        self.disconnect()
        if self.dsn != None:
            self.connection = psycopg2.connect(self.dsn)
        else:
            self.connection = psycopg2.connect(host = self.host, port = self.port, dbname = self.database, user = self.user, password = self.password)

    def disconnect(self):
        if self.connection != None:
            self.connection.close()

    def translate_attrs(self, attrs: tuple | None = None) -> tuple | None:
        if attrs == None: return None

        return tuple([
            json.dumps(attr) if isinstance(attr, list) or isinstance(attr, dict) else attr
            for attr in attrs
        ])

    def type_attrs(self, attrs: tuple | None = None, alt_type: str = 'jsonb') -> str | None:
        if attrs == None: return None

        return "(" + (", ".join(["%s" + ("::" + alt_type if isinstance(attr, list) or isinstance(attr, dict) else "") for attr in attrs])) + ");"

    def execute_function(
        self,
        function_name: str,
        attrs: tuple | None = None
    ):
        if self.connection != None:
            try:
                cursor = self.connection.cursor(cursor_factory = RealDictCursor)
                cursor.callproc(function_name, self.translate_attrs(attrs))
                try:
                    ids = cursor.fetchone()
                except:
                    ids = None
                self.connection.commit()

                return ids
            except Exception as e:
                self.connection.rollback()
                log.error('Unable to execute function {function_name}'.format(function_name = function_name), exc_info = e)
        
        return None
    
    def execute_tabular_function(
        self,
        function_name: str,
        attrs: tuple | None = None
    ):
        if self.connection != None:
            try:
                cursor = self.connection.cursor(cursor_factory = RealDictCursor)

                if attrs == None:
                    command = function_name + "()"
                else:
                    command = function_name + "(" + (", ".join(["%s" for x in range(len(attrs))])) + ");"

                cursor.execute("SELECT * FROM {}".format(command), self.translate_attrs(attrs))
                
                try:
                    ids = cursor.fetchall()
                except:
                    ids = None
                self.connection.commit()

                return ids
            except Exception as e:
                self.connection.rollback()
                log.error('Unable to execute tabular function {function_name}'.format(function_name = function_name), exc_info = e)
        
        return None
    
    def execute_stored_procedure(
        self,
        stored_procedure_name: str,
        attrs: tuple | None = None
    ):
        if self.connection != None:
            try:
                cursor = self.connection.cursor()

                if attrs == None:
                    command = stored_procedure_name + "()"
                else:
                    command = stored_procedure_name + self.type_attrs(attrs, 'jsonb')

                cursor.execute("CALL {}".format(command), self.translate_attrs(attrs))
                
                self.connection.commit()
            except Exception as e:
                self.connection.rollback()
                log.error('Unable to execute stored procedure {stored_procedure_name}'.format(stored_procedure_name = stored_procedure_name), exc_info = e)
        
        return None
        
    def execute_non_query(
        self,
        query: str,
        attrs: tuple | None = None
    ):
        if self.connection != None:
            try:
                cursor = self.connection.cursor()
                cursor.execute(query, self.translate_attrs(attrs))
                try:
                    #row_count = cursor.rowcount
                    ids = cursor.fetchone()
                except:
                    ids = None
                self.connection.commit()

                return ids
            except Exception as e:
                self.connection.rollback()
                log.error('Unable to execute non query {query}'.format(query = query), exc_info = e)
        
        return None

    def execute_query(
        self,
        query: str,
        attrs: tuple | None = None,
        return_dictionary: bool = False
    ):
        if self.connection != None:
            try:
                if return_dictionary:
                    cursor = self.connection.cursor(cursor_factory = RealDictCursor)
                else:
                    cursor = self.connection.cursor()
                cursor.execute(query, self.translate_attrs(attrs))
                records = cursor.fetchall()
                self.connection.commit()

                return records
            except Exception as e:
                self.connection.rollback()
                log.error('Unable to execute query {query}'.format(query = query), exc_info = e)

        return None
