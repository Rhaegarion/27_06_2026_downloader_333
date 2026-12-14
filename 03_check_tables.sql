/* ==========================================================================
   03_check_tables.sql  -  compares the database with the original schema
   --------------------------------------------------------------------------
   Lists every difference between Collation_Standard as it is now and
   Collation_Standard_Schema_Overall.sql: missing tables, missing columns,
   wrong type, wrong size or wrong NULL setting.
   Result "ALL 33 TABLES AND 176 COLUMNS MATCH" means it is exact.
   ========================================================================== */
USE [Collation_Standard];
GO
SET NOCOUNT ON;

DECLARE @expected TABLE (
    table_name  sysname,
    column_name sysname,
    data_type   sysname,
    max_length  int NULL,      -- characters; -1 = max
    is_nullable varchar(3)
);

INSERT INTO @expected (table_name, column_name, data_type, max_length, is_nullable) VALUES
    (N'TpmDetails', N'TpmNo', N'varchar', 250, 'YES'),
    (N'TpmDetails', N'MsgId', N'decimal', NULL, 'YES'),
    (N'ToDetails', N'ToId', N'int', NULL, 'NO'),
    (N'ToDetails', N'ToName', N'varchar', 250, 'NO'),
    (N'TempAudio', N'AudioFile', N'varchar', 250, 'YES'),
    (N'TcNo', N'Name', N'varchar', 250, 'NO'),
    (N'TargetProfile', N'TargetId', N'decimal', NULL, 'NO'),
    (N'TargetProfile', N'Name', N'varchar', 100, 'YES'),
    (N'TargetProfile', N'Nationality', N'varchar', 100, 'YES'),
    (N'TargetProfile', N'PhoneNo', N'varchar', 100, 'YES'),
    (N'TargetProfile', N'Location', N'varchar', 100, 'YES'),
    (N'TargetProfile', N'ActivitiesId', N'int', NULL, 'YES'),
    (N'TargetProfile', N'NatureofTransaction', N'varchar', 100, 'YES'),
    (N'TargetProfile', N'Passport', N'varchar', 100, 'YES'),
    (N'TargetProfile', N'Bankdetails', N'varchar', 255, 'YES'),
    (N'TargetProfile', N'otherinfo', N'varchar', 1000, 'YES'),
    (N'TargetProfile', N'GroupId', N'int', NULL, 'YES'),
    (N'TargetProfile', N'HandsetNo', N'varchar', 100, 'YES'),
    (N'Summits', N'SummitId', N'decimal', NULL, 'NO'),
    (N'Summits', N'Name', N'varchar', 1000, 'NO'),
    (N'Summits', N'Type', N'varchar', 100, 'YES'),
    (N'Summits', N'Date', N'datetime', NULL, 'NO'),
    (N'Summits', N'Venue', N'varchar', 100, 'YES'),
    (N'Summits', N'Participants', N'varchar', 1000, 'YES'),
    (N'Summits', N'Observers', N'varchar', 1000, 'YES'),
    (N'Summits', N'Reference', N'varchar', 1000, 'YES'),
    (N'SubCategoryDetails', N'SubCategoryId', N'int', NULL, 'NO'),
    (N'SubCategoryDetails', N'CategoryName', N'varchar', 500, 'NO'),
    (N'SubCategoryDetails', N'SubCategoryName', N'varchar', 500, 'NO'),
    (N'Status', N'LoginId', N'int', NULL, 'NO'),
    (N'Status', N'LoginName', N'varchar', 100, 'NO'),
    (N'Status', N'Status', N'varchar', 50, 'NO'),
    (N'StationMaster', N'StationId', N'int', NULL, 'NO'),
    (N'StationMaster', N'StationName', N'varchar', 50, 'NO'),
    (N'StationMaster', N'StationCode', N'varchar', 50, 'NO'),
    (N'StationDetails', N'StationId', N'int', NULL, 'NO'),
    (N'StationDetails', N'StationName', N'varchar', 100, 'NO'),
    (N'Signatory', N'Name', N'varchar', 250, 'NO'),
    (N'Signatory', N'StationId', N'int', NULL, 'YES'),
    (N'Personality', N'PersonalityId', N'decimal', NULL, 'NO'),
    (N'Personality', N'Name', N'varchar', 500, 'NO'),
    (N'Personality', N'Country', N'varchar', 100, 'NO'),
    (N'Personality', N'Designation', N'varchar', 1000, 'YES'),
    (N'Personality', N'ActivitiesId', N'int', NULL, 'YES'),
    (N'Personality', N'PhoneNo', N'varchar', 1000, 'YES'),
    (N'Personality', N'Passport', N'varchar', 500, 'YES'),
    (N'Personality', N'BankDetails', N'varchar', 1000, 'YES'),
    (N'Personality', N'otherinfo', N'varchar', 5000, 'YES'),
    (N'Personality', N'Reference', N'varchar', 1000, 'YES'),
    (N'Month', N'MonthId', N'int', NULL, 'NO'),
    (N'Month', N'MonthName', N'varchar', 50, 'NO'),
    (N'MessageDetails', N'MessageId', N'decimal', NULL, 'NO'),
    (N'MessageDetails', N'MessageNo', N'varchar', 10, 'YES'),
    (N'MessageDetails', N'MessageDate', N'datetime', NULL, 'NO'),
    (N'MessageDetails', N'Classification', N'nvarchar', 100, 'YES'),
    (N'MessageDetails', N'EndTime', N'nvarchar', 4000, 'YES'),
    (N'MessageDetails', N'CallReferenceNo', N'nvarchar', 4000, 'YES'),
    (N'MessageDetails', N'LinkId', N'int', NULL, 'YES'),
    (N'MessageDetails', N'LanguageofCall', N'nvarchar', 100, 'YES'),
    (N'MessageDetails', N'MessageType', N'nvarchar', 50, 'YES'),
    (N'MessageDetails', N'StartTime', N'nvarchar', 4000, 'YES'),
    (N'MessageDetails', N'Duration', N'nvarchar', 4000, 'YES'),
    (N'MessageDetails', N'Subject', N'nvarchar', -1, 'YES'),
    (N'MessageDetails', N'CallingNo', N'varchar', 4000, 'YES'),
    (N'MessageDetails', N'CalledNo', N'varchar', 4000, 'YES'),
    (N'MessageDetails', N'TranscribedBy', N'int', NULL, 'NO'),
    (N'MessageDetails', N'LoggedBy', N'int', NULL, 'YES'),
    (N'MessageDetails', N'CategoryId', N'int', NULL, 'YES'),
    (N'MessageDetails', N'CallingParty', N'nvarchar', 4000, 'YES'),
    (N'MessageDetails', N'CalledParty', N'nvarchar', 4000, 'YES'),
    (N'MessageDetails', N'MsgText', N'text', NULL, 'YES'),
    (N'MessageDetails', N'Note', N'nvarchar', 4000, 'YES'),
    (N'MessageDetails', N'FileName', N'varchar', 4000, 'YES'),
    (N'MessageDetails', N'FaxPages', N'varchar', 50, 'YES'),
    (N'MessageDetails', N'Addressee', N'varchar', 500, 'YES'),
    (N'MessageDetails', N'LanguageId', N'int', NULL, 'YES'),
    (N'MessageDetails', N'Utility', N'varchar', 50, 'YES'),
    (N'MessageDetails', N'Checked', N'varchar', 50, 'YES'),
    (N'MessageDetails', N'Priority', N'varchar', 100, 'YES'),
    (N'MessageDetails', N'Thi', N'varchar', 50, 'YES'),
    (N'MessageDetails', N'Mode', N'varchar', 50, 'YES'),
    (N'MessageDetails', N'CalledGroupId', N'int', NULL, 'YES'),
    (N'MessageDetails', N'CallingGroupId', N'int', NULL, 'YES'),
    (N'MessageDetails', N'Info', N'varchar', 500, 'YES'),
    (N'MessageDetails', N'Summary', N'text', NULL, 'YES'),
    (N'MessageDetails', N'Comments', N'text', NULL, 'YES'),
    (N'MessageDetails', N'CdNo', N'varchar', 250, 'YES'),
    (N'MessageDetails', N'FileNo', N'varchar', 250, 'YES'),
    (N'MessageDetails', N'TcNo', N'varchar', 250, 'YES'),
    (N'MessageDetails', N'Tli', N'varchar', 50, 'YES'),
    (N'MessageDetails', N'cmbadd', N'varchar', 100, 'YES'),
    (N'MessageDetails', N'cmbinfo', N'varchar', 100, 'YES'),
    (N'MessageDetails', N'Collated', N'varchar', 50, 'YES'),
    (N'MessageDetails', N'DespatchDate', N'datetime', NULL, 'YES'),
    (N'MessageDetails', N'OK', N'varchar', 50, 'YES'),
    (N'MessageDetails', N'DB_insertionTime', N'datetime', NULL, 'YES'),
    (N'MessageDetails', N'Subcentric', N'varchar', 500, 'YES'),
    (N'MessageDetails', N'InfoSubcentric', N'varchar', 500, 'YES'),
    (N'MessageDetails', N'Branch', N'varchar', 100, 'YES'),
    (N'MessageDetails', N'StationId', N'int', NULL, 'YES'),
    (N'MessageDetails', N'Region', N'varchar', 100, 'YES'),
    (N'MessageDetails', N'Country', N'varchar', 100, 'YES'),
    (N'MessageDetails', N'Domain', N'varchar', 100, 'YES'),
    (N'MessageDetails', N'SubCategory', N'varchar', 500, 'YES'),
    (N'MessageDetails', N'GpsLocation', N'varchar', 500, 'YES'),
    (N'MessageDetails', N'UserGroup', N'varchar', 500, 'YES'),
    (N'Login', N'EmpId', N'int', NULL, 'NO'),
    (N'Login', N'EmpName', N'varchar', 100, 'NO'),
    (N'Login', N'IdNo', N'varchar', 50, 'YES'),
    (N'Login', N'Unit', N'varchar', 100, 'NO'),
    (N'Login', N'Rank', N'varchar', 100, 'YES'),
    (N'Login', N'UserName', N'varchar', 100, 'YES'),
    (N'Login', N'Password', N'varchar', 50, 'NO'),
    (N'Login', N'Shortform', N'varchar', 50, 'YES'),
    (N'LinkDetails', N'LinkId', N'int', NULL, 'NO'),
    (N'LinkDetails', N'LinkName', N'varchar', 100, 'NO'),
    (N'LinkDetails', N'FileNo', N'varchar', 250, 'YES'),
    (N'LanguageDetails', N'LanguageId', N'int', NULL, 'NO'),
    (N'LanguageDetails', N'LanguageName', N'varchar', 100, 'NO'),
    (N'IPADDRESS', N'Column 0', N'numeric', NULL, 'YES'),
    (N'IPADDRESS', N'Column 1', N'numeric', NULL, 'YES'),
    (N'IPADDRESS', N'Column 2', N'varchar', 50, 'YES'),
    (N'IPADDRESS', N'Column 3', N'varchar', 50, 'YES'),
    (N'IPADDRESS', N'Column 4', N'varchar', 50, 'YES'),
    (N'IPADDRESS', N'Column 5', N'varchar', 50, 'YES'),
    (N'IPADDRESS', N'Column 6', N'varchar', 50, 'YES'),
    (N'IPADDRESS', N'Column 7', N'varchar', 50, 'YES'),
    (N'Institutions', N'InstitutionId', N'decimal', NULL, 'NO'),
    (N'Institutions', N'Name', N'varchar', 500, 'NO'),
    (N'Institutions', N'Country', N'varchar', 100, 'NO'),
    (N'Institutions', N'Details', N'varchar', 5000, 'YES'),
    (N'Institutions', N'Profile', N'varchar', 5000, 'YES'),
    (N'Institutions', N'Reference', N'varchar', 1000, 'YES'),
    (N'GroupDetails', N'GroupID', N'decimal', NULL, 'NO'),
    (N'GroupDetails', N'GroupName', N'varchar', 100, 'NO'),
    (N'FreeRecords', N'Password', N'varchar', 100, 'YES'),
    (N'Firms', N'FirmsId', N'decimal', NULL, 'NO'),
    (N'Firms', N'Name', N'varchar', 500, 'NO'),
    (N'Firms', N'Country', N'varchar', 100, 'NO'),
    (N'Firms', N'Details', N'varchar', 5000, 'YES'),
    (N'Firms', N'Projects', N'varchar', 5000, 'YES'),
    (N'Firms', N'Reference', N'varchar', 1000, 'YES'),
    (N'FaxDetails', N'SampleId', N'decimal', NULL, 'NO'),
    (N'FaxDetails', N'Type', N'varchar', 50, 'YES'),
    (N'FaxDetails', N'SampleData', N'image', NULL, 'NO'),
    (N'FaxDetails', N'Comments', N'varchar', 100, 'NO'),
    (N'ExportPath', N'Export_Id', N'int', NULL, 'NO'),
    (N'ExportPath', N'Case_Name', N'varchar', 100, 'NO'),
    (N'ExportPath', N'Path', N'varchar', 1000, 'NO'),
    (N'Exercises', N'ExerciseId', N'decimal', NULL, 'NO'),
    (N'Exercises', N'Year', N'varchar', 50, 'NO'),
    (N'Exercises', N'Month', N'varchar', 50, 'NO'),
    (N'Exercises', N'Name', N'varchar', 1000, 'NO'),
    (N'Exercises', N'Description', N'varchar', 8000, 'YES'),
    (N'DomainDetails', N'DomainId', N'int', NULL, 'NO'),
    (N'DomainDetails', N'DomainName', N'varchar', 100, 'NO'),
    (N'CountryDetails', N'CountryId', N'decimal', NULL, 'NO'),
    (N'CountryDetails', N'CountryName', N'varchar', 100, 'NO'),
    (N'Continents', N'ContinentId', N'int', NULL, 'NO'),
    (N'Continents', N'Continent', N'varchar', 100, 'NO'),
    (N'Continents', N'Country', N'varchar', 100, 'NO'),
    (N'CategoryDetailsNew', N'CategoryId', N'int', NULL, 'NO'),
    (N'CategoryDetailsNew', N'Domain', N'varchar', 100, 'NO'),
    (N'CategoryDetailsNew', N'CategoryName', N'varchar', 500, 'NO'),
    (N'CategoryDetailsNew', N'Addressee', N'varchar', 500, 'YES'),
    (N'CategoryDetailsNew', N'Info', N'varchar', 500, 'YES'),
    (N'CategoryDetails', N'CategoryId', N'int', NULL, 'NO'),
    (N'CategoryDetails', N'CategoryName', N'varchar', 100, 'NO'),
    (N'CategoryDetails', N'Addressee', N'varchar', 250, 'YES'),
    (N'BranchDetails', N'BranchId', N'int', NULL, 'NO'),
    (N'BranchDetails', N'BranchName', N'varchar', 100, 'NO'),
    (N'Activitydetails', N'ActivitiesId', N'decimal', NULL, 'NO'),
    (N'Activitydetails', N'ActivityName', N'varchar', 100, 'NO'),
    (N'Abbreviations', N'AbbreviationId', N'decimal', NULL, 'NO'),
    (N'Abbreviations', N'ShortForm', N'varchar', 100, 'NO'),
    (N'Abbreviations', N'LongForm', N'varchar', 1000, 'NO');

;WITH actual AS (
    SELECT c.TABLE_NAME, c.COLUMN_NAME, c.DATA_TYPE, c.CHARACTER_MAXIMUM_LENGTH, c.IS_NULLABLE
    FROM INFORMATION_SCHEMA.COLUMNS c
    WHERE c.TABLE_SCHEMA = 'dbo'
)
SELECT problem, table_name, column_name, expected, found
INTO #diff
FROM (
    SELECT CASE
               WHEN NOT EXISTS (SELECT 1 FROM INFORMATION_SCHEMA.TABLES t
                                WHERE t.TABLE_SCHEMA = 'dbo' AND t.TABLE_NAME = e.table_name) THEN 'TABLE MISSING'
               WHEN a.COLUMN_NAME IS NULL THEN 'COLUMN MISSING'
               WHEN a.DATA_TYPE <> e.data_type THEN 'WRONG TYPE'
               WHEN e.max_length IS NOT NULL AND ISNULL(a.CHARACTER_MAXIMUM_LENGTH, -999) <> e.max_length THEN 'WRONG SIZE'
               WHEN a.IS_NULLABLE <> e.is_nullable THEN 'WRONG NULL SETTING'
           END AS problem,
           e.table_name, e.column_name,
           CONCAT(e.data_type, ISNULL('(' + CAST(e.max_length AS varchar(10)) + ')', ''), ' nullable=', e.is_nullable) AS expected,
           CASE WHEN a.COLUMN_NAME IS NULL THEN NULL ELSE
           CONCAT(a.DATA_TYPE, ISNULL('(' + CAST(a.CHARACTER_MAXIMUM_LENGTH AS varchar(10)) + ')', ''), ' nullable=', a.IS_NULLABLE) END AS found
    FROM @expected e
    LEFT JOIN actual a ON a.TABLE_NAME = e.table_name AND a.COLUMN_NAME = e.column_name
) d
WHERE problem IS NOT NULL;

IF EXISTS (SELECT 1 FROM #diff)
    SELECT DISTINCT problem, table_name,
           CASE WHEN problem = 'TABLE MISSING' THEN NULL ELSE column_name END AS column_name,
           CASE WHEN problem = 'TABLE MISSING' THEN NULL ELSE expected END AS expected,
           found
    FROM #diff
    ORDER BY table_name, column_name;
ELSE
    SELECT 'ALL 33 TABLES AND 176 COLUMNS MATCH' AS result;

-- primary keys and IDENTITY columns, for a quick look
SELECT t.name AS table_name, c.name AS identity_column, ic.seed_value, ic.increment_value,
       ic.is_not_for_replication
FROM sys.identity_columns ic
JOIN sys.columns c ON c.object_id = ic.object_id AND c.column_id = ic.column_id
JOIN sys.tables  t ON t.object_id = ic.object_id
ORDER BY t.name;

DROP TABLE #diff;
GO
